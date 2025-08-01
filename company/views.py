from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from rest_framework import status
from drf_spectacular.utils import extend_schema, OpenApiResponse
from django.shortcuts import get_object_or_404
from decimal import Decimal
from typing import Callable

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
    # Приводит Decimal к строковому виду без лишних нулей, например: 150.00 -> "150"

    if value is None:
        return "0"
    if value == value.quantize(1):  # целое число
        return str(int(value))
    return format(value.normalize(), "f")  # обрезает незначащие нули


def _collect_override(
    all_qs,
    get_setting: Callable[[object], Decimal],
    default: Decimal,
    name_extractor: Callable[[object], str],
) -> list[dict]:
    # Для каждого объекта из all_qs пытаемся взять сохранённую настройку, иначе — дефолт (в этом случае 0) и форматируем
    result = []
    for obj in all_qs:
        try:
            price = get_setting(obj)
        except Exception:  # DoesNotExist-подобное
            price = default
        result.append({"name": name_extractor(obj), "price": _fmt_price(price)})
    return result


def _collect_company_settings(company: CompanyProfile) -> dict:
    """
    Возвращает только явно сохранённые компанией переопределения + формулу.
    Если какая-то категория не настроена — просто будет пустой список.
    """

    def serialize_override(queryset, related_attr_name):
        result = []
        for setting in queryset.all():
            target = getattr(setting, related_attr_name)
            name = getattr(target, "code", None) or getattr(target, "name", None)
            result.append({"name": name, "price": _fmt_price(setting.price)})
        return result

    formats = serialize_override(company.format_settings, "format")
    papers = serialize_override(company.paper_settings, "paper")
    colors = serialize_override(company.color_settings, "color")
    finishings = serialize_override(company.finishing_settings, "finishing")
    deliveries = serialize_override(company.delivery_settings, "delivery")

    formula_value = company.formula.expression if hasattr(company, "formula") else ""

    return {
        "formats": formats,
        "colors": colors,
        "papers": papers,
        "finishings": finishings,
        "deliveries": deliveries,
        "formula": formula_value,
    }


class CompanyDirectorySettingsAPIView(APIView):
    permission_classes = (AllowAny,)

    @extend_schema(
        tags=["Company"],
        responses={200: CompanySettingsSerializer},
        description="Получить текущие настройки цен и формулу для компании. Берёт первую компанию, пока нет аутентификации.",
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
        serializer = CompanySettingsSerializer(payload)
        return Response(serializer.data, status=status.HTTP_200_OK)


class CompanyPriceSettingsAPIView(APIView):
    permission_classes = (AllowAny,)

    @extend_schema(
        tags=["Company"],
        request=CompanySettingsSerializer,
        responses={200: OpenApiResponse(description="Настройки сохранены")},
        description="Обновить или задать цены по категориям и формулу для компании.",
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
                company=company, format=fmt, defaults={"price": item["price"]}
            )

        # Бумага
        for item in validated.get("papers", []):
            pap = get_object_or_404(Paper, name=item["name"])
            CompanyPaperSetting.objects.update_or_create(
                company=company, paper=pap, defaults={"price": item["price"]}
            )

        # Цветовые коэффициенты / наценки
        for item in validated.get("colors", []):
            col = get_object_or_404(ColorCoefficient, name=item["name"])
            CompanyColorSetting.objects.update_or_create(
                company=company, color=col, defaults={"price": item["price"]}
            )

        # Финишинг
        for item in validated.get("finishings", []):
            fin = get_object_or_404(Finishing, name=item["name"])
            CompanyFinishingSetting.objects.update_or_create(
                company=company, finishing=fin, defaults={"price": item["price"]}
            )

        # Доставка
        for item in validated.get("deliveries", []):
            d = get_object_or_404(DeliveryOption, name=item["name"])
            CompanyDeliverySetting.objects.update_or_create(
                company=company, delivery=d, defaults={"price": item["price"]}
            )

        # Формула
        Formula.objects.update_or_create(
            company=company, defaults={"expression": validated.get("formula", "")}
        )

        return Response({"detail": "saved"}, status=status.HTTP_200_OK)
