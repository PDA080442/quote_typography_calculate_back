from rest_framework import serializers
from decimal import Decimal, InvalidOperation
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema_serializer, OpenApiExample

from .models import PrintOrder
from users.models import CompanyProfile
from catalogue.models import (
    CompanyFormatSetting,
    CompanyPaperSetting,
    CompanyColorSetting,
    CompanyFinishingSetting,
    CompanyDeliverySetting,
    Format,
    Paper,
    ColorCoefficient,
    DeliveryOption,
    Finishing,
)


def _fmt_decimal(d: Decimal) -> str:
    # Приводит Decimal к компактной строке (целое без .00, иначе нормализует)
    if d is None:
        return "0"
    if d == d.quantize(1):
        return str(int(d))
    return format(d.normalize(), "f")


class PrintOrderSerializer(serializers.ModelSerializer):
    class Meta:
        model = PrintOrder
        fields = [
            "id",
            "company",
            "format",
            "paper",
            "color",
            "quantity",
            "finishing",
            "delivery",
            "address",
            "comment",
            "total_price",
            "price_breakdown",
            "created_at",
        ]
        read_only_fields = ["total_price", "price_breakdown", "created_at"]


@extend_schema_serializer(
    component_name="QuoteOptions",
    examples=[
        OpenApiExample(
            "Example quote options",
            summary="Available override options with prices",
            value={
                "formats": [{"name": "A4", "price": "150"}],
                "papers": [{"name": "офсетная 80 г/кв. м", "price": "12"}],
                "colorOptions": [{"name": "4+4", "price": "50"}],
                "finishings": [{"name": "ламинация", "price": "7"}],
                "deliveryOptions": [{"name": "Курьер", "price": "220"}],
            },
            response_only=True,
        )
    ],
)
class QuoteOptionsSerializer(serializers.Serializer):
    formats = serializers.ListSerializer(
        child=serializers.DictField(), help_text="Форматы с кодами и ценами"
    )
    papers = serializers.ListSerializer(
        child=serializers.DictField(), help_text="Типы бумаги с названиями и ценами"
    )
    colorOptions = serializers.ListSerializer(
        child=serializers.DictField(), help_text="Цветности с ценами"
    )
    finishings = serializers.ListSerializer(
        child=serializers.DictField(), help_text="Варианты финишинга с ценами"
    )
    deliveryOptions = serializers.ListSerializer(
        child=serializers.DictField(), help_text="Доставка с ценами"
    )


@extend_schema_serializer(
    component_name="QuoteCreateRequest",
    examples=[
        OpenApiExample(
            "Example request",
            summary="Тело запроса на создание котировки (передаём цены напрямую)",
            value={
                "format": "150",
                "color": "50",
                "paper": "12",
                "quantity": 1000,
                "finishing": "7,5",
                "delivery": "220",
                "address": "ул. Примерная, 10",
                "comment": "Нужно срочно",
            },
            request_only=True,
        )
    ],
)
class QuoteCreateSerializer(serializers.Serializer):
    format = serializers.CharField(
        help_text="Базовая цена формата, например '150' или код 'A4'"
    )
    color = serializers.CharField(
        help_text="Цена цветности, например '50' или название '4+4'"
    )
    paper = serializers.CharField(
        help_text="Цена бумаги, например '12' или название 'офсетная 80 г/кв. м'"
    )
    quantity = serializers.IntegerField(min_value=1, help_text="Тираж")
    finishing = serializers.CharField(
        required=False,
        allow_blank=True,
        help_text="Финишинг как строка-цена или перечисление через запятую, например '7' или '7,5'",
    )
    delivery = serializers.CharField(
        help_text="Цена доставки, например '220' или название 'Курьер'"
    )
    address = serializers.CharField(help_text="Адрес доставки / получения")
    comment = serializers.CharField(
        required=False, allow_blank=True, help_text="Комментарий от клиента"
    )

    def _parse_decimal_or_none(self, raw: str) -> Decimal | None:
        try:
            return Decimal(str(raw))
        except (InvalidOperation, TypeError):
            return None

    def create(self, validated_data):
        """
        Делает расчёт по фиксированной формуле, создаёт PrintOrder и возвращает его.
        Поддерживает режим, когда передаются прямые цены (числа в строках) — тогда обходятся справочники,
        и режим с lookup по именам/кодам (если не парсятся как Decimal).
        """
        company = self.context.get("company") or CompanyProfile.objects.first()
        if not company:
            raise serializers.ValidationError("Компания не найдена.")

        raw_format = validated_data["format"]
        raw_paper = validated_data["paper"]
        raw_color = validated_data["color"]
        raw_delivery = validated_data["delivery"]
        finishing_raw = validated_data.get("finishing", "") or ""
        quantity = validated_data["quantity"]

        # Попытка разобрать вход как прямые цены
        base_price = self._parse_decimal_or_none(raw_format)
        paper_cost = self._parse_decimal_or_none(raw_paper)
        color_cost = self._parse_decimal_or_none(raw_color)
        delivery_cost = self._parse_decimal_or_none(raw_delivery)

        # Объекты-фоллбеки для связей
        fmt_obj = None
        paper_obj = None
        color_obj = None
        delivery_obj = None

        # Если формат не число, ищет по коду или override
        if base_price is None:
            fmt_code = raw_format.strip()
            try:
                fmt_setting = CompanyFormatSetting.objects.get(
                    company=company, format__code=fmt_code
                )
                base_price = fmt_setting.price
                fmt_obj = fmt_setting.format
            except CompanyFormatSetting.DoesNotExist:
                fmt_obj = get_object_or_404(Format, code=fmt_code)
                base_price = fmt_obj.base_price
        else:
            fmt_obj = Format.objects.first()  # placeholder, т.к. не привязан по коду

        # Бумага (аналогично)
        if paper_cost is None:
            paper_name = raw_paper.strip()
            try:
                paper_setting = CompanyPaperSetting.objects.get(
                    company=company, paper__name=paper_name
                )
                paper_cost = paper_setting.price
                paper_obj = paper_setting.paper
            except CompanyPaperSetting.DoesNotExist:
                paper_obj = get_object_or_404(Paper, name=paper_name)
                paper_cost = paper_obj.price_per_unit
        else:
            paper_obj = Paper.objects.first()

        # Цветность
        if color_cost is None:
            color_name = raw_color.strip()
            try:
                color_setting = CompanyColorSetting.objects.get(
                    company=company, color__name=color_name
                )
                color_cost = color_setting.price
                color_obj = color_setting.color
            except CompanyColorSetting.DoesNotExist:
                color_obj = get_object_or_404(ColorCoefficient, name=color_name)
                color_cost = color_obj.value
        else:
            color_obj = ColorCoefficient.objects.first()

        # Доставка
        if delivery_cost is None:
            delivery_name = raw_delivery.strip()
            try:
                delivery_setting = CompanyDeliverySetting.objects.get(
                    company=company, delivery__name=delivery_name
                )
                delivery_cost = delivery_setting.price
                delivery_obj = delivery_setting.delivery
            except CompanyDeliverySetting.DoesNotExist:
                delivery_obj = get_object_or_404(DeliveryOption, name=delivery_name)
                delivery_cost = delivery_obj.price
        else:
            delivery_obj = DeliveryOption.objects.first()

        # Финишинг: строка цен через запятую или lookup по имени
        finish_cost = Decimal(0)
        finishing_objs = []
        # Попытка как список цен
        parts = [p.strip() for p in finishing_raw.split(",") if p.strip()]
        parsed_prices = []
        for p in parts:
            dec = self._parse_decimal_or_none(p)
            if dec is not None:
                parsed_prices.append(dec)
            else:
                # lookup по имени / override
                try:
                    fs_setting = CompanyFinishingSetting.objects.get(
                        company=company, finishing__name=p
                    )
                    finish_cost += fs_setting.price
                    finishing_objs.append(fs_setting.finishing)
                except CompanyFinishingSetting.DoesNotExist:
                    fin_obj = get_object_or_404(Finishing, name=p)
                    finish_cost += fin_obj.price
                    finishing_objs.append(fin_obj)
        if parsed_prices:
            finish_cost += sum(parsed_prices)

        # Гарантирует, что цены установлены
        if (
            base_price is None
            or paper_cost is None
            or color_cost is None
            or delivery_cost is None
        ):
            raise serializers.ValidationError(
                "Не удалось разобрать одну из компонент цены (format/paper/color/delivery)."
            )

        # Формула: (base_price + color_cost + paper_cost + finish_cost) * quantity + delivery_cost
        subtotal_per_unit = base_price + color_cost + paper_cost + finish_cost
        total = subtotal_per_unit * quantity + delivery_cost

        breakdown = {
            "formatCost": _fmt_decimal(base_price),
            "colorCost": _fmt_decimal(color_cost),
            "paperCost": _fmt_decimal(paper_cost),
            "finishingCost": _fmt_decimal(finish_cost),
            "deliveryCost": _fmt_decimal(delivery_cost),
            "total": _fmt_decimal(total),
        }

        # Создаёт заказ, подставляя заглушки для связей (если реальные объекты не определены выше)
        order = PrintOrder.objects.create(
            company=company,
            format=fmt_obj,
            paper=paper_obj,
            color=color_obj,
            quantity=quantity,
            delivery=delivery_obj,
            address=validated_data.get("address", ""),
            comment=validated_data.get("comment", ""),
            total_price=total,
            price_breakdown=breakdown,
        )
        if finishing_objs:
            order.finishing.set(finishing_objs)

        return order


@extend_schema_serializer(
    component_name="PriceBreakdown",
    examples=[
        OpenApiExample(
            "Example breakdown",
            summary="Пример разбивки цены",
            value={
                "formatCost": "150",
                "colorCost": "50",
                "paperCost": "12",
                "finishingCost": "7",
                "deliveryCost": "220",
                "total": "219220",
            },
            response_only=True,
        )
    ],
)
class PriceBreakdownSerializer(serializers.Serializer):
    formatCost = serializers.DecimalField(max_digits=14, decimal_places=2)
    colorCost = serializers.DecimalField(max_digits=14, decimal_places=2)
    paperCost = serializers.DecimalField(max_digits=14, decimal_places=2)
    finishingCost = serializers.DecimalField(max_digits=14, decimal_places=2)
    deliveryCost = serializers.DecimalField(max_digits=14, decimal_places=2)
    total = serializers.DecimalField(max_digits=16, decimal_places=2)


@extend_schema_serializer(
    component_name="QuoteCreateResponse",
    examples=[
        OpenApiExample(
            "Example response",
            summary="Ответ с id созданной котировки",
            value={"id": "123e4567-e89b-12d3-a456-426614174000"},
            response_only=True,
        )
    ],
)
class QuoteCreateResponseSerializer(serializers.Serializer):
    id = serializers.CharField()
