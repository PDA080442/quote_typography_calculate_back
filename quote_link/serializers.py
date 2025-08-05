from rest_framework import serializers
from .models import QuoteLink
from users.models import CompanyProfile
from orders.serializers import QuoteOptionsSerializer


def _serialize_override(qs, related_field_name):
    """
    Собирает из Override-настроек список {name, price}.
    """
    arr = []
    for setting in qs.all():
        target = getattr(setting, related_field_name)
        name = getattr(target, "code", None) or getattr(target, "name")
        price = getattr(setting, "price")
        price_str = str(price.normalize() if hasattr(price, "normalize") else price)
        arr.append({"name": name, "price": price_str})
    return arr


class QuoteLinkSerializer(serializers.ModelSerializer):
    """
    Сериализатор для создания новой уникальной ссылки.
    """

    class Meta:
        model = QuoteLink
        fields = ("token", "expires_at")
        read_only_fields = ("token",)


class QuoteLinkOptionsSerializer(serializers.ModelSerializer):
    """
    Сериализатор для GET /quote/{token}/:
    """

    options = serializers.SerializerMethodField()

    class Meta:
        model = QuoteLink
        fields = ("token", "options")

    def get_options(self, obj) -> dict:
        company = CompanyProfile.objects.first()
        if not company:
            return {}

        # собирает ровно тот же словарь, что и QuoteOptionsSerializer ждёт на вход
        data = {
            "formats": _serialize_override(company.format_settings, "format"),
            "papers": _serialize_override(company.paper_settings, "paper"),
            "colorOptions": _serialize_override(company.color_settings, "color"),
            "finishings": _serialize_override(company.finishing_settings, "finishing"),
            "deliveryOptions": _serialize_override(
                company.delivery_settings, "delivery"
            ),
        }
        return QuoteOptionsSerializer(data).data
