from rest_framework import serializers
from drf_spectacular.utils import extend_schema_serializer, OpenApiExample
from decimal import Decimal
from django.shortcuts import get_object_or_404

from catalogue.models import (
    Format,
    Paper,
    ColorCoefficient,
    Finishing,
    DeliveryOption,
    CompanyFormatSetting,
    CompanyPaperSetting,
    CompanyColorSetting,
    CompanyFinishingSetting,
    CompanyDeliverySetting,
)
from users.models import CompanyProfile


def _fmt_price(value: Decimal | None) -> str:
    # Форматирует Decimal в компактную строку для API
    if value is None:
        return "0"
    if value == value.quantize(1):
        return str(int(value))
    return format(value.normalize(), "f")


class PriceItemSerializer(serializers.Serializer):
    name = serializers.CharField(
        help_text="Идентификатор опции, например код формата или название бумаги"
    )
    price = serializers.CharField(
        help_text="Цена в виде строки, например '150.00' или наценка"
    )

    def validate_price(self, value):
        try:
            Decimal(value)
        except Exception:
            raise serializers.ValidationError("Неправильный формат цены.")
        return value


@extend_schema_serializer(
    component_name="CompanySettings",
    examples=[
        OpenApiExample(
            "Пример ответа настроек",
            summary="Текущие цены компании и формула",
            value={
                "formats": [{"name": "A4", "price": "150.00"}],
                "colorOptions": [{"name": "4+4", "price": "50.00"}],
                "papers": [{"name": "offset 80 g/sq.m", "price": "12.00"}],
                "finishings": [{"name": "lamination", "price": "7.00"}],
                "deliveryOptions": [{"name": "Courier", "price": "220.00"}],
                "formula": "(base_price + color_cost + paper_cost + finish_cost) * quantity + delivery_cost",
            },
            response_only=True,
        ),
        OpenApiExample(
            "Пример запроса обновления",
            summary="Тело запроса для обновления цен",
            value={
                "formats": [{"name": "A4", "price": "120.00"}],
                "colorOptions": [{"name": "4+4", "price": "60.00"}],
                "papers": [{"name": "офсетная 80 г/кв. м", "price": "11.50"}],
                "finishings": [{"name": "ламинация", "price": "5.00"}],
                "deliveryOptions": [{"name": "Courier", "price": "200.00"}],
            },
            request_only=True,
        ),
    ],
)
class CompanySettingsSerializer(serializers.Serializer):
    formats = PriceItemSerializer(
        help_text="Форматы с переопределёнными ценами", many=True, required=False
    )
    colorOptions = PriceItemSerializer(
        source="color_options",
        help_text="Цветовые коэффициенты / наценки",
        many=True,
        required=False,
    )
    papers = PriceItemSerializer(
        help_text="Типы бумаги с ценами", many=True, required=False
    )
    finishings = PriceItemSerializer(
        help_text="Варианты финишинга с ценами", many=True, required=False
    )
    deliveryOptions = PriceItemSerializer(
        source="delivery_options",
        help_text="Способы доставки с ценами",
        many=True,
        required=False,
    )
    formula = serializers.CharField(
        help_text="Строка формулы для расчёта итоговой цены",
        read_only=True,
        required=False,
    )

    def to_internal_value(self, data):
        # Поддержка snake_case на входе
        transformed = dict(data)
        if "color_options" in data and "colorOptions" not in data:
            transformed["colorOptions"] = data["color_options"]
        if "delivery_options" in data and "deliveryOptions" not in data:
            transformed["deliveryOptions"] = data["delivery_options"]
        return super().to_internal_value(transformed)
    
    def validate_formula(self, value):
        if not value or not value.strip():
            raise serializers.ValidationError("Формула не может быть пустой.")
        forbidden = ["import", "__", "eval", "exec"]
        lowered = value.lower()
        for token in forbidden:
            if token in lowered:
                raise serializers.ValidationError(
                    f"Запрещённое выражение в формуле: {token}"
                )
        return value

    def to_representation(self, instance):
        if isinstance(instance, CompanyProfile):
            # Собирает переопределённые цены по категориям
            def serialize_override(queryset, related_field_name):
                result = []
                for setting in queryset.all():
                    target = getattr(setting, related_field_name)
                    name = getattr(target, "code", None) or getattr(
                        target, "name", None
                    )
                    result.append({"name": name, "price": _fmt_price(setting.price)})
                return result

            payload = {
                "formats": serialize_override(instance.format_settings, "format"),
                "color_options": serialize_override(instance.color_settings, "color"),
                "papers": serialize_override(instance.paper_settings, "paper"),
                "finishings": serialize_override(
                    instance.finishing_settings, "finishing"
                ),
                "delivery_options": serialize_override(
                    instance.delivery_settings, "delivery"
                ),
            }
            return super().to_representation(payload)
        else:
            return super().to_representation(instance)

    def save(self, company: CompanyProfile):
        """
        Применяет переопределённые цены для компании.
        """
        if not hasattr(self, "validated_data"):
            raise RuntimeError("Serializer must be validated before calling save()")

        category_map = {
            "formats": (Format, CompanyFormatSetting, "format", "code"),
            "color_options": (ColorCoefficient, CompanyColorSetting, "color", "name"),
            "papers": (Paper, CompanyPaperSetting, "paper", "name"),
            "finishings": (Finishing, CompanyFinishingSetting, "finishing", "name"),
            "delivery_options": (
                DeliveryOption,
                CompanyDeliverySetting,
                "delivery",
                "name",
            ),
        }

        for field_key, (
            source_model,
            override_model,
            related_name,
            lookup_field,
        ) in category_map.items():
            incoming_list = self.validated_data.get(field_key, [])
            for item in incoming_list:
                lookup_value = item["name"]
                price = Decimal(item["price"])
                lookup_kwargs = {lookup_field: lookup_value}
                target_obj = get_object_or_404(source_model, **lookup_kwargs)
                override_kwargs = {"company": company, related_name: target_obj}
                override_model.objects.update_or_create(
                    **override_kwargs, defaults={"price": price}
                )

        return company