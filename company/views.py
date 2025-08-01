from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from rest_framework import status
from drf_spectacular.utils import extend_schema, OpenApiResponse
from django.shortcuts import get_object_or_404
from decimal import Decimal

from users.models import CompanyProfile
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
from formula.models import Formula
from .serializers import CompanySettingsSerializer


def _fmt_price(value: Decimal | None) -> str:
    if value is None:
        return "0"
    if value == value.quantize(1):
        return str(int(value))
    return format(value.normalize(), "f")


def _collect_company_settings(company: CompanyProfile) -> dict:
    def serialize_override(queryset, related_field_name):
        result = []
        for setting in queryset.all():
            target = getattr(setting, related_field_name)
            name = getattr(target, "code", None) or getattr(target, "name", None)
            result.append({"name": name, "price": _fmt_price(setting.price)})
        return result

    formats = serialize_override(company.format_settings, "format")
    papers = serialize_override(company.paper_settings, "paper")
    color_options = serialize_override(company.color_settings, "color")
    finishings = serialize_override(company.finishing_settings, "finishing")
    delivery_options = serialize_override(company.delivery_settings, "delivery")

    formula_value = ""
    # Берём формулу, если есть
    formula_obj = getattr(company, "formula", None)
    if formula_obj:
        formula_value = formula_obj.expression or ""

    return {
        "formats": formats,
        "color_options": color_options,  # internal snake_case
        "papers": papers,
        "finishings": finishings,
        "delivery_options": delivery_options,  # internal snake_case
        "formula": formula_value,
    }


class CompanyDirectorySettingsAPIView(APIView):
    permission_classes = (AllowAny,)

    @extend_schema(
        tags=["Company"],
        responses={200: CompanySettingsSerializer},
        description=(
            "Получить текущие переопределённые цены и формулу для компании. "
            "Берёт первую компанию, пока нет аутентификации."
        ),
    )
    def get(self, request):
        company = CompanyProfile.objects.first()
        if not company:
            return Response(
                {
                    "detail": "Профиль компании не найден. Создайте хотя бы одну компанию."
                },
                status=status.HTTP_400_BAD_REQUEST,
            )
        payload = _collect_company_settings(company)
        # Передаем словарь в сериализатор: поля сериализатора camelCase, но
        # internal source — snake_case, поэтому работает.
        serializer = CompanySettingsSerializer(instance=payload)
        return Response(serializer.data, status=status.HTTP_200_OK)


class CompanyPriceSettingsAPIView(APIView):
    permission_classes = (AllowAny,)

    @extend_schema(
        tags=["Company"],
        request=CompanySettingsSerializer,
        responses={200: OpenApiResponse(description="Настройки сохранены")},
        description=(
            "Обновить или задать переопределённые цены по категориям и формулу для компании."
        ),
    )
    def post(self, request):
        company = CompanyProfile.objects.first()
        if not company:
            return Response(
                {
                    "detail": "Профиль компании не найден. Создайте хотя бы одну компанию."
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = CompanySettingsSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        validated = serializer.validated_data

        # Форматы
        for item in validated.get("formats", []):
            fmt = get_object_or_404(Format, code=item["name"])
            CompanyFormatSetting.objects.update_or_create(
                company=company, format=fmt, defaults={"price": Decimal(item["price"])}
            )

        # Бумага
        for item in validated.get("papers", []):
            pap = get_object_or_404(Paper, name=item["name"])
            CompanyPaperSetting.objects.update_or_create(
                company=company, paper=pap, defaults={"price": Decimal(item["price"])}
            )

        # Цветовые опции / коэффициенты
        for item in validated.get("color_options", []):
            col = get_object_or_404(ColorCoefficient, name=item["name"])
            CompanyColorSetting.objects.update_or_create(
                company=company, color=col, defaults={"price": Decimal(item["price"])}
            )

        # Финишинг
        for item in validated.get("finishings", []):
            fin = get_object_or_404(Finishing, name=item["name"])
            CompanyFinishingSetting.objects.update_or_create(
                company=company,
                finishing=fin,
                defaults={"price": Decimal(item["price"])},
            )

        # Доставка
        for item in validated.get("delivery_options", []):
            d = get_object_or_404(DeliveryOption, name=item["name"])
            CompanyDeliverySetting.objects.update_or_create(
                company=company, delivery=d, defaults={"price": Decimal(item["price"])}
            )

        # Формула
        Formula.objects.update_or_create(
            company=company, defaults={"expression": validated.get("formula", "")}
        )

        return Response({"detail": "saved"}, status=status.HTTP_200_OK)
