from rest_framework import serializers
from .models import PrintOrder
from users.models import CompanyProfile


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
            "comment",
        ]


class QuoteRequestSerializer(serializers.Serializer):
    company = serializers.SlugRelatedField(
        slug_field="slug",
        queryset=CompanyProfile.objects.all(),
        required=False,
        help_text="Слаг компании; если не указан — берётся первая доступная.",
    )
    format = serializers.CharField(help_text="Код формата, например A4")
    paper = serializers.CharField(
        help_text="Название бумаги, например 'офсетная 80 г/кв. м'"
    )
    color = serializers.CharField(help_text="Название цветности, например '4+4'")
    quantity = serializers.IntegerField(min_value=1, help_text="Тираж")
    finishing = serializers.ListSerializer(
        child=serializers.CharField(),
        required=False,
        help_text="Список финишингов по имени",
    )
    delivery = serializers.CharField(help_text="Название способа доставки")

    def validate_finishing(self, value):
        if not isinstance(value, list):
            raise serializers.ValidationError("Finishing must be a list of strings.")
        return value


class PriceBreakdownSerializer(serializers.Serializer):
    base_price = serializers.CharField()
    color_cost = serializers.CharField()
    paper_cost = serializers.CharField()
    finish_cost = serializers.CharField()
    delivery_cost = serializers.CharField()
    subtotal_per_unit = serializers.CharField()
    total = serializers.CharField()
