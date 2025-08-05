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


def _fmt_decimal(value: Decimal) -> str:
    """
    Преобразует Decimal в строку без лишних нулей
    """
    if value is None:
        return "0"
    if value == value.quantize(1):
        return str(int(value))
    return format(value.normalize(), "f")


def _parse_decimal(raw: str) -> Decimal | None:
    """
    Пытается конвертировать строку raw в Decimal.
    Возвращает None, если raw не число.
    """
    try:
        return Decimal(str(raw))
    except (InvalidOperation, TypeError):
        return None


def _find_override_by_price(company, Model, price: Decimal, price_field: str = "price"):
    """
    Ищет запись OverrideModel с ценой == price.
    Возвращает экземпляр модели или None.
    """
    return Model.objects.filter(company=company, **{price_field: price}).first()


def _find_catalog_by_price(Model, price: Decimal, price_field: str):
    """
    Ищет запись CatalogModel с ценой == price или возвращает первый объект.
    """
    obj = Model.objects.filter(**{price_field: price}).first()
    return obj or Model.objects.first()


def _resolve_by_price(
    raw: str,
    company,
    OverrideModel,
    CatalogModel,
    related_name: str,
    catalog_price_field: str,
):
    """
    Парсит raw как число и пытается:
      1) найти OverrideModel по price,
      2) иначе найти CatalogModel по catalog_price_field.
    Возвращает (price, связанный объект) или (None, None).
    """
    dec = _parse_decimal(raw)
    if dec is None:
        return None, None

    override = _find_override_by_price(company, OverrideModel, dec)
    if override:
        return override.price, getattr(override, related_name)

    catalog = _find_catalog_by_price(CatalogModel, dec, catalog_price_field)
    return dec, catalog


def _resolve_component(
    raw: str,
    company,
    OverrideModel,
    CatalogModel,
    related_name: str,
    lookup_field: str,
    catalog_price_field: str,
):
    """
    Универсальный метод получения цены и связанного объекта.
    Сначала пытается как число (_resolve_by_price),
    затем как код/название через related_name__lookup_field.
    """
    # путь для числа
    price, obj = _resolve_by_price(
        raw, company, OverrideModel, CatalogModel, related_name, catalog_price_field
    )
    if price is not None:
        return price, obj

    # путь для текста
    key = raw.strip()
    try:
        setting = OverrideModel.objects.get(
            company=company, **{f"{related_name}__{lookup_field}": key}
        )
        return setting.price, getattr(setting, related_name)
    except OverrideModel.DoesNotExist:
        catalog_obj = get_object_or_404(CatalogModel, **{lookup_field: key})
        return getattr(catalog_obj, catalog_price_field), catalog_obj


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
            "Пример опций",
            summary="Справочные опции с текущими ценами",
            value={
                "formats": [{"name": "A4", "price": "150"}],
                "papers": [{"name": "офсетная 80 г/кв. м", "price": "12"}],
                "colorOptions": [{"name": "4+4", "price": "50"}],
                "finishings": [{"name": "ламинация", "price": "7"}],
                "deliveryOptions": [{"name": "Курьер", "price": "220"}],
            },
            response_only=True,
        ),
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
        child=serializers.DictField(), help_text="Финишинг с ценами"
    )
    deliveryOptions = serializers.ListSerializer(
        child=serializers.DictField(), help_text="Доставка с ценами"
    )


@extend_schema_serializer(
    component_name="QuoteCreateRequest",
    examples=[
        OpenApiExample(
            "Пример запроса",
            summary="Создание котировки, передача цен напрямую",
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
        ),
    ],
)
class QuoteCreateSerializer(serializers.Serializer):
    format = serializers.CharField(help_text="Цена формата или его код")
    color = serializers.CharField(help_text="Цена цветности или ее название")
    paper = serializers.CharField(help_text="Цена бумаги или ее название")
    quantity = serializers.IntegerField(min_value=1, help_text="Тираж заказа")
    finishing = serializers.CharField(
        required=False,
        allow_blank=True,
        help_text="Цена финишинга через запятую или список цен",
    )
    delivery = serializers.CharField(help_text="Цена доставки или способ")
    address = serializers.CharField(help_text="Адрес доставки/получения")
    comment = serializers.CharField(
        required=False, allow_blank=True, help_text="Комментарий клиента"
    )

    def _calculate(self, validated_data):
        """
        Рассчитывает цены по всем компонентам и возвращает результаты.
        """
        company = self.context.get("company") or CompanyProfile.objects.first()
        if not company:
            raise serializers.ValidationError("Компания не найдена.")

        q = validated_data
        # вычисляет все части цены
        base_price, fmt_obj = _resolve_component(
            q["format"],
            company,
            CompanyFormatSetting,
            Format,
            "format",
            "code",
            "base_price",
        )
        color_cost, color_obj = _resolve_component(
            q["color"],
            company,
            CompanyColorSetting,
            ColorCoefficient,
            "color",
            "name",
            "value",
        )
        paper_cost, paper_obj = _resolve_component(
            q["paper"],
            company,
            CompanyPaperSetting,
            Paper,
            "paper",
            "name",
            "price_per_unit",
        )
        delivery_cost, delivery_obj = _resolve_component(
            q["delivery"],
            company,
            CompanyDeliverySetting,
            DeliveryOption,
            "delivery",
            "name",
            "price",
        )

        # финишинг: суммирует цены из строки
        finish_cost = Decimal(0)
        finishing_objs = []
        for part in filter(
            None, (p.strip() for p in q.get("finishing", "").split(","))
        ):
            price, obj = _resolve_component(
                part,
                company,
                CompanyFinishingSetting,
                Finishing,
                "finishing",
                "name",
                "price",
            )
            finish_cost += price
            if obj:
                finishing_objs.append(obj)

        qty = q["quantity"]
        subtotal = base_price + color_cost + paper_cost + finish_cost
        total = subtotal * qty + delivery_cost

        return {
            "breakdown": {
                "formatCost": _fmt_decimal(base_price),
                "colorCost": _fmt_decimal(color_cost),
                "paperCost": _fmt_decimal(paper_cost),
                "finishingCost": _fmt_decimal(finish_cost),
                "deliveryCost": _fmt_decimal(delivery_cost),
                "total": _fmt_decimal(total),
            },
            "objects": (fmt_obj, paper_obj, color_obj, delivery_obj, finishing_objs),
            "total": total,
        }

    def create(self, validated_data):
        """
        Создает PrintOrder на основе рассчитанных данных.
        """
        data = self._calculate(validated_data)
        breakdown = data["breakdown"]
        fmt_obj, paper_obj, color_obj, delivery_obj, finishing_objs = data["objects"]

        order = PrintOrder.objects.create(
            company=self.context.get("company") or CompanyProfile.objects.first(),
            format=fmt_obj,
            paper=paper_obj,
            color=color_obj,
            quantity=validated_data["quantity"],
            delivery=delivery_obj,
            address=validated_data.get("address", ""),
            comment=validated_data.get("comment", ""),
            total_price=data["total"],
            price_breakdown=breakdown,
        )
        if finishing_objs:
            order.finishing.set(finishing_objs)
        return order


@extend_schema_serializer(
    component_name="PriceBreakdown",
    examples=[
        OpenApiExample(
            "Пример разбивки",
            summary="Расчет стоимости по блокам и итогу",
            value={
                "formatCost": "150",
                "colorCost": "50",
                "paperCost": "12",
                "finishingCost": "7",
                "deliveryCost": "220",
                "total": "219220",
            },
            response_only=True,
        ),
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
            "Пример ответа",
            summary="Ответ содержит id сохраненной котировки",
            value={"id": "123e4567-e89b-12d3-a456-426614174000"},
            response_only=True,
        ),
    ],
)
class QuoteCreateResponseSerializer(serializers.Serializer):
    id = serializers.CharField()
