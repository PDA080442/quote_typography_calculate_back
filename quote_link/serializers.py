from rest_framework import serializers
from .models import QuoteLink
from orders.serializers import QuoteOptionsSerializer
from users.models import CompanyProfile
from orders.views import serialize_override


class QuoteLinkOptionsSerializer(serializers.ModelSerializer):
    """
    Сериализатор для GET-запроса по токену:
    возвращает сам токен и все опции котировки.
    """

    token = serializers.UUIDField(read_only=True)
    options = serializers.SerializerMethodField()

    class Meta:
        model = QuoteLink
        fields = ("token", "options")

    def get_options(self, obj):
        company = CompanyProfile.objects.first()
        if not company:
            return {}

        return {
            "formats": serialize_override(company.format_settings, "format"),
            "papers": serialize_override(company.paper_settings, "paper"),
            "colorOptions": serialize_override(company.color_settings, "color"),
            "finishings": serialize_override(company.finishing_settings, "finishing"),
            "deliveryOptions": serialize_override(
                company.delivery_settings, "delivery"
            ),
        }
