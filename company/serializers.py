from rest_framework import serializers
from drf_spectacular.utils import extend_schema_serializer, OpenApiExample


class PriceItemSerializer(serializers.Serializer):
    name = serializers.CharField(
        help_text="Идентификатор опции, например код формата или название бумаги"
    )
    price = serializers.CharField(
        help_text="Цена в виде строки, например '150.00' или наценка"
    )


@extend_schema_serializer(
    component_name="CompanySettings",
    examples=[
        OpenApiExample(
            "Пример ответа настроек",
            summary="Текущие цены компании и формула",
            value={
                "formats": [{"name": "A4", "price": "150.00"}],
                "colors": [{"name": "4+4", "price": "50.00"}],
                "papers": [{"name": "офсетная 80 г/кв. м", "price": "12.00"}],
                "finishings": [{"name": "ламинация", "price": "7.00"}],
                "deliveries": [{"name": "Курьер", "price": "220.00"}],
                "formula": "base_price + quantity * paper_cost + color_coeff + finish_cost + delivery_fee",
            },
            response_only=True,
        ),
        OpenApiExample(
            "Пример запроса обновления",
            summary="Тело запроса для обновления цен и формулы",
            value={
                "formats": [{"name": "A4", "price": "120.00"}],
                "colors": [{"name": "4+4", "price": "60.00"}],
                "papers": [{"name": "офсетная 80 г/кв. м", "price": "11.50"}],
                "finishings": [{"name": "ламинация", "price": "5.00"}],
                "deliveries": [{"name": "Курьер", "price": "200.00"}],
                "formula": "base_price + quantity * paper_cost + color_coeff + finish_cost + delivery_fee",
            },
            request_only=True,
        ),
    ],
)
class CompanySettingsSerializer(serializers.Serializer):
    formats = serializers.ListSerializer(
        child=PriceItemSerializer(), help_text="Форматы с переопределёнными ценами"
    )
    colors = serializers.ListSerializer(
        child=PriceItemSerializer(), help_text="Цветовые коэффициенты / наценки"
    )
    papers = serializers.ListSerializer(
        child=PriceItemSerializer(), help_text="Типы бумаги с ценами"
    )
    finishings = serializers.ListSerializer(
        child=PriceItemSerializer(), help_text="Варианты финишинга с ценами"
    )
    deliveries = serializers.ListSerializer(
        child=PriceItemSerializer(), help_text="Способы доставки с ценами"
    )
    formula = serializers.CharField(
        help_text="Строка формулы для расчёта итоговой цены"
    )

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
