from rest_framework import serializers
from drf_spectacular.utils import extend_schema_serializer, OpenApiExample
from decimal import Decimal


class PriceItemSerializer(serializers.Serializer):
    name = serializers.CharField(
        help_text="Идентификатор опции, например код формата или название бумаги"
    )
    price = serializers.CharField(
        help_text="Цена в виде строки, например '150.00' или наценка"
    )

    def validate_price(self, value):
        # Приводим к Decimal, но храним как строку (внешне) — проверка корректности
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
                "papers": [{"name": "офсетная 80 г/кв. м", "price": "12.00"}],
                "finishings": [{"name": "ламинация", "price": "7.00"}],
                "deliveryOptions": [{"name": "Курьер", "price": "220.00"}],
                "formula": "base_price + quantity * paper_cost + color_coeff + finish_cost + delivery_fee",
            },
            response_only=True,
        ),
        OpenApiExample(
            "Пример запроса обновления",
            summary="Тело запроса для обновления цен и формулы",
            value={
                "formats": [{"name": "A4", "price": "120.00"}],
                "colorOptions": [{"name": "4+4", "price": "60.00"}],
                "papers": [{"name": "офсетная 80 г/кв. м", "price": "11.50"}],
                "finishings": [{"name": "ламинация", "price": "5.00"}],
                "deliveryOptions": [{"name": "Курьер", "price": "200.00"}],
                "formula": "base_price + quantity * paper_cost + color_coeff + finish_cost + delivery_fee",
            },
            request_only=True,
        ),
    ],
)
class CompanySettingsSerializer(serializers.Serializer):
    formats = PriceItemSerializer(
        help_text="Форматы с переопределёнными ценами", many=True
    )
    colorOptions = PriceItemSerializer(
        source="color_options", help_text="Цветовые коэффициенты / наценки", many=True
    )
    papers = PriceItemSerializer(help_text="Типы бумаги с ценами", many=True)
    finishings = PriceItemSerializer(help_text="Варианты финишинга с ценами", many=True)
    deliveryOptions = PriceItemSerializer(
        source="delivery_options", help_text="Способы доставки с ценами", many=True
    )
    formula = serializers.CharField(
        help_text="Строка формулы для расчёта итоговой цены"
    )

    def to_internal_value(self, data):
        # Поддержать приём как camelCase, так и snake_case на входе (на всякий случай)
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
