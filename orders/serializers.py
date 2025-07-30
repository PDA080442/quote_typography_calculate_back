from rest_framework import serializers
from .models import PrintOrder, PriceBreakdown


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
