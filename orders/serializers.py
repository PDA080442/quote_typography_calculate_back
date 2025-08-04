from rest_framework import serializers
from decimal import Decimal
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
            "client_name",
            "client_email",
            "client_phone",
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
            summary="Тело запроса на создание котировки",
            value={
                "format": ["A4"],
                "color": ["4+4"],
                "paper": ["офсетная 80 г/кв. м"],
                "quantity": 1000,
                "finishing": ["ламинация"],
                "delivery": ["Курьер"],
                "address": "ул. Примерная, 10",
                "comment": "Нужно срочно",
                "client_name": "Иван",
                "client_email": "ivan@example.com",
                "client_phone": "+37060000000",
            },
            request_only=True,
        )
    ],
)
class QuoteCreateSerializer(serializers.Serializer):
    format = serializers.ListField(
        child=serializers.CharField(),
        help_text="Массив, берётся первый элемент — код формата, например ['A4']",
    )
    color = serializers.ListField(
        child=serializers.CharField(),
        help_text="Массив, берётся первый элемент — цветность, например ['4+4']",
    )
    paper = serializers.ListField(
        child=serializers.CharField(),
        help_text="Массив, берётся первый элемент — название бумаги, например ['офсетная 80 г/кв. м']",
    )
    quantity = serializers.IntegerField(min_value=1, help_text="Тираж")
    finishing = serializers.ListField(
        child=serializers.CharField(), required=False, help_text="Список финишингов"
    )
    delivery = serializers.ListField(
        child=serializers.CharField(),
        help_text="Массив, берётся первый элемент — способ доставки, например ['Курьер']",
    )
    address = serializers.CharField(help_text="Адрес доставки / получения")
    comment = serializers.CharField(
        required=False, allow_blank=True, help_text="Комментарий от клиента"
    )
    client_name = serializers.CharField(required=False, allow_blank=True)
    client_email = serializers.EmailField(required=False, allow_blank=True)
    client_phone = serializers.CharField(required=False, allow_blank=True)

    def validate_format(self, value):
        if not isinstance(value, list) or len(value) == 0:
            raise serializers.ValidationError("Format must be a non-empty list.")
        return value

    def validate_color(self, value):
        if not isinstance(value, list) or len(value) == 0:
            raise serializers.ValidationError("Color must be a non-empty list.")
        return value

    def validate_paper(self, value):
        if not isinstance(value, list) or len(value) == 0:
            raise serializers.ValidationError("Paper must be a non-empty list.")
        return value

    def validate_delivery(self, value):
        if not isinstance(value, list) or len(value) == 0:
            raise serializers.ValidationError("Delivery must be a non-empty list.")
        return value

    def create(self, validated_data):
        """
        Делает расчёт по фиксированной формуле, создаёт PrintOrder и возвращает его.
        """
        company = self.context.get("company") or CompanyProfile.objects.first()
        if not company:
            raise serializers.ValidationError("Компания не найдена.")

        fmt_code = validated_data["format"][0]
        paper_name = validated_data["paper"][0]
        color_name = validated_data["color"][0]
        delivery_name = validated_data["delivery"][0]
        finishing_names = validated_data.get("finishing", [])

        # Получает переопределённые настройки (404, если нет)
        fmt_setting = get_object_or_404(
            CompanyFormatSetting, company=company, format__code=fmt_code
        )
        paper_setting = get_object_or_404(
            CompanyPaperSetting, company=company, paper__name=paper_name
        )
        color_setting = get_object_or_404(
            CompanyColorSetting, company=company, color__name=color_name
        )

        finish_cost = Decimal(0)
        if finishing_names:
            finish_settings = CompanyFinishingSetting.objects.filter(
                company=company, finishing__name__in=finishing_names
            ).select_related("finishing")
            existing = {fs.finishing.name for fs in finish_settings}
            missing = set(finishing_names) - existing
            if missing:
                raise serializers.ValidationError(
                    f"Финишинг(и) не настроены: {', '.join(missing)}"
                )
            for fs in finish_settings:
                finish_cost += fs.price

        delivery_setting = get_object_or_404(
            CompanyDeliverySetting, company=company, delivery__name=delivery_name
        )

        quantity = validated_data["quantity"]

        # Компоненты стоимости
        base_price = fmt_setting.price
        color_cost = color_setting.price
        paper_cost = paper_setting.price
        delivery_cost = delivery_setting.price

        # Фиксированная формула: (base_price + color_cost + paper_cost + finish_cost) * quantity + delivery_cost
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

        # Создаёт заказ
        order = PrintOrder.objects.create(
            company=company,
            format=fmt_setting.format,
            paper=paper_setting.paper,
            color=color_setting.color,
            quantity=quantity,
            delivery=delivery_setting.delivery,
            address=validated_data.get("address", ""),
            comment=validated_data.get("comment", ""),
            client_name=validated_data.get("client_name", ""),
            client_email=validated_data.get("client_email", ""),
            client_phone=validated_data.get("client_phone", ""),
            total_price=total,
            price_breakdown=breakdown,
        )
        if finishing_names:
            order.finishing.set(Finishing.objects.filter(name__in=finishing_names))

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
