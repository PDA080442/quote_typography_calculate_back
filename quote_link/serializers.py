from rest_framework import serializers
from .models import QuoteLink
from users.models import CompanyProfile
from orders.serializers import QuoteOptionsSerializer
from .utils import serialize_override


class QuoteLinkSerializer(serializers.ModelSerializer):
    """
    Сериализатор для создания новой уникальной ссылки.
    Отдаёт только token и expires_at.
    """

    class Meta:
        model = QuoteLink
        fields = ("token", "expires_at")
        read_only_fields = ("token",)


class QuoteLinkOptionsSerializer(serializers.ModelSerializer):
    """
    Сериализатор для GET /quote/links/{token}/:
    Возвращает token и справочные опции котировки.
    """

    options = serializers.SerializerMethodField()

    class Meta:
        model = QuoteLink
        fields = ("token", "options")

    def get_options(self, obj) -> dict:
        company = CompanyProfile.objects.first()
        if not company:
            return {}

        data = {
            "formats": serialize_override(company.format_settings, "format"),
            "papers": serialize_override(company.paper_settings, "paper"),
            "colorOptions": serialize_override(company.color_settings, "color"),
            "finishings": serialize_override(company.finishing_settings, "finishing"),
            "deliveryOptions": serialize_override(
                company.delivery_settings, "delivery"
            ),
        }
        return QuoteOptionsSerializer(data).data


class QuoteLinkUseSerializer(serializers.Serializer):
    """
    Сериализатор для POST /quote/links/use/:
    В body обязательно token + все поля QuoteCreateSerializer.
    """

    token = serializers.UUIDField(help_text="Уникальный токен ссылки")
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
        required=False, allow_blank=True, help_text="Комментарий клиента"
    )
