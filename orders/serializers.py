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
    format = serializers.CharField(help_text="Базовая цена формата или код")
    color = serializers.CharField(help_text="Цена цветности или название")
    paper = serializers.CharField(help_text="Цена бумаги или название")
    quantity = serializers.IntegerField(min_value=1, help_text="Тираж")
    finishing = serializers.CharField(
        required=False,
        allow_blank=True,
        help_text="Финишинг-цена или перечисление через запятую",
    )
    delivery = serializers.CharField(help_text="Цена доставки или название")
    address = serializers.CharField(help_text="Адрес доставки / получения")
    comment = serializers.CharField(
        required=False, allow_blank=True, help_text="Комментарий"
    )

    def _parse_decimal(self, raw: str) -> Decimal | None:
        try:
            return Decimal(str(raw))
        except (InvalidOperation, TypeError):
            return None

    def _resolve_override_or_default(
        self,
        raw: str,
        company,
        OverrideModel,
        CatalogModel,
        lookup_field,
        catalog_price_field,
    ):
        """
        Сначала пытается взять raw как Decimal
        Если не число, ищет OverrideModel
        Если не найдено — fallback get CatalogModel и берет его catalog_price_field
        Возвращает (Decimal price, CatalogModel instance or None)
        """
        val = self._parse_decimal(raw)
        if val is not None:
            return val, None

        filter_kwargs = {lookup_field: raw.strip()}
        try:
            setting = OverrideModel.objects.get(company=company, **filter_kwargs)
            return setting.price, getattr(setting, lookup_field)
        except OverrideModel.DoesNotExist:
            catalog_obj = get_object_or_404(CatalogModel, **filter_kwargs)
            return getattr(catalog_obj, catalog_price_field), catalog_obj

    def _calculate_breakdown(self, validated_data):
        company = self.context.get("company") or CompanyProfile.objects.first()
        if not company:
            raise serializers.ValidationError("Компания не найдена.")

        q = validated_data
        # базовые компоненты
        base_price, fmt_obj = self._resolve_override_or_default(
            q["format"], company, CompanyFormatSetting, Format, "code", "base_price"
        )
        color_cost, color_obj = self._resolve_override_or_default(
            q["color"], company, CompanyColorSetting, ColorCoefficient, "name", "value"
        )
        paper_cost, paper_obj = self._resolve_override_or_default(
            q["paper"], company, CompanyPaperSetting, Paper, "name", "price_per_unit"
        )
        delivery_cost, delivery_obj = self._resolve_override_or_default(
            q["delivery"],
            company,
            CompanyDeliverySetting,
            DeliveryOption,
            "name",
            "price",
        )

        # финишинг
        finish_cost = Decimal(0)
        finishing_objs = []
        for part in filter(
            None, (p.strip() for p in q.get("finishing", "").split(","))
        ):
            dec = self._parse_decimal(part)
            if dec is not None:
                finish_cost += dec
            else:
                price, obj = self._resolve_override_or_default(
                    part, company, CompanyFinishingSetting, Finishing, "name", "price"
                )
                finish_cost += price
                if obj:
                    finishing_objs.append(obj)

        quantity = q["quantity"]
        subtotal = base_price + color_cost + paper_cost + finish_cost
        total = subtotal * quantity + delivery_cost

        breakdown = {
            "formatCost": _fmt_decimal(base_price),
            "colorCost": _fmt_decimal(color_cost),
            "paperCost": _fmt_decimal(paper_cost),
            "finishingCost": _fmt_decimal(finish_cost),
            "deliveryCost": _fmt_decimal(delivery_cost),
            "total": _fmt_decimal(total),
        }

        return {
            "breakdown": breakdown,
            "objects": {
                "format": fmt_obj,
                "color": color_obj,
                "paper": paper_obj,
                "delivery": delivery_obj,
                "finishing": finishing_objs,
            },
            "total": total,
        }

    def create(self, validated_data):
        data = self._calculate_breakdown(validated_data)
        b = data["breakdown"]
        objs = data["objects"]

        order = PrintOrder.objects.create(
            company=self.context.get("company") or CompanyProfile.objects.first(),
            format=objs["format"],
            paper=objs["paper"],
            color=objs["color"],
            quantity=validated_data["quantity"],
            delivery=objs["delivery"],
            address=validated_data.get("address", ""),
            comment=validated_data.get("comment", ""),
            total_price=data["total"],
            price_breakdown=b,
        )
        if objs["finishing"]:
            order.finishing.set(objs["finishing"])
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
