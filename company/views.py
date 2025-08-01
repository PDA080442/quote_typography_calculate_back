from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from rest_framework import status
from drf_spectacular.utils import extend_schema, OpenApiResponse
from django.shortcuts import get_object_or_404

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


def _collect_company_settings(company: CompanyProfile) -> dict:
    # Собирает текущие ценовые настройки компании с откатом на глобальные значения.

    formats = []
    for f in Format.objects.all():
        try:
            setting = company.format_settings.get(format=f)
            price = setting.price
        except CompanyFormatSetting.DoesNotExist:
            price = f.base_price
        formats.append({"name": f.code, "price": str(price)})

    papers = []
    for p in Paper.objects.all():
        try:
            setting = company.paper_settings.get(paper=p)
            price = setting.price
        except CompanyPaperSetting.DoesNotExist:
            price = p.price_per_unit
        papers.append({"name": p.name, "price": str(price)})

    colors = []
    for c in ColorCoefficient.objects.all():
        try:
            setting = company.color_settings.get(color=c)
            price = setting.price
        except CompanyColorSetting.DoesNotExist:
            price = c.value
        colors.append({"name": c.name, "price": str(price)})

    finishings = []
    for f in Finishing.objects.all():
        try:
            setting = company.finishing_settings.get(finishing=f)
            price = setting.price
        except CompanyFinishingSetting.DoesNotExist:
            price = f.price
        finishings.append({"name": f.name, "price": str(price)})

    deliveries = []
    for d in DeliveryOption.objects.all():
        try:
            setting = company.delivery_settings.get(delivery=d)
            price = setting.price
        except CompanyDeliverySetting.DoesNotExist:
            price = d.price
        deliveries.append({"name": d.name, "price": str(price)})

    formula_value = ""
    if hasattr(company, "formula"):
        formula_value = company.formula.expression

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
