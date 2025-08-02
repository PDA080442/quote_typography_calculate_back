from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from rest_framework import status
from drf_spectacular.utils import extend_schema, OpenApiResponse
from django.shortcuts import get_object_or_404
from decimal import Decimal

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
from users.models import CompanyProfile
from .serializers import DirectoryOptionsSerializer, CompanySelectionSerializer


class DirectoryOptionsAPIView(APIView):
    permission_classes = (AllowAny,)

    @extend_schema(
        tags=["Directory"],
        responses={200: DirectoryOptionsSerializer},
        description="Получить все доступные справочные опции (форматы, бумага, финишинг, цвет, доставка).",
    )
    def get(self, request):
        data = {
            "formats": [
                {"code": f.code, "name": f.name or f.code} for f in Format.objects.all()
            ],
            "papers": [{"code": p.name, "name": p.name} for p in Paper.objects.all()],
            "finishings": [
                {"code": f.name, "name": f.name} for f in Finishing.objects.all()
            ],
            "colorOptions": [
                {"code": c.name, "name": c.name} for c in ColorCoefficient.objects.all()
            ],
            "deliveryOptions": [
                {"code": d.name, "name": d.name} for d in DeliveryOption.objects.all()
            ],
        }
        return Response(DirectoryOptionsSerializer(data).data)


class CompanySelectAPIView(APIView):
    permission_classes = (AllowAny,)

    @extend_schema(
        tags=["Directory"],
        request=CompanySelectionSerializer,
        responses={200: OpenApiResponse(description="Выбор справочных опций сохранён")},
        description=(
            "Выбор справочных опций, которые компания хочет использовать. "
            "Создаёт соответствующие записи настроек (без цен) с нулевыми значениями."
        ),
    )
    def post(self, request):
        serializer = CompanySelectionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        company = CompanyProfile.objects.first()
        if not company:
            return Response(
                {
                    "detail": "Профиль компании не найден. Создайте хотя бы одну компанию."
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Форматы
        incoming_formats = set(data.get("formats", []))
        existing_format_settings = CompanyFormatSetting.objects.filter(
            company=company
        ).select_related("format")
        for setting in existing_format_settings:
            if setting.format.code not in incoming_formats:
                setting.delete()
        for code in incoming_formats:
            fmt = get_object_or_404(Format, code=code)
            CompanyFormatSetting.objects.update_or_create(
                company=company, format=fmt, defaults={"price": Decimal(0)}
            )

        # Бумаги
        incoming_papers = set(data.get("papers", []))
        existing_paper_settings = CompanyPaperSetting.objects.filter(
            company=company
        ).select_related("paper")
        for setting in existing_paper_settings:
            if setting.paper.name not in incoming_papers:
                setting.delete()
        for name in incoming_papers:
            pap = get_object_or_404(Paper, name=name)
            CompanyPaperSetting.objects.update_or_create(
                company=company, paper=pap, defaults={"price": Decimal(0)}
            )

        # Финишинг
        incoming_finishings = set(data.get("finishings", []))
        existing_finishing_settings = CompanyFinishingSetting.objects.filter(
            company=company
        ).select_related("finishing")
        for setting in existing_finishing_settings:
            if setting.finishing.name not in incoming_finishings:
                setting.delete()
        for name in incoming_finishings:
            fin = get_object_or_404(Finishing, name=name)
            CompanyFinishingSetting.objects.update_or_create(
                company=company, finishing=fin, defaults={"price": Decimal(0)}
            )

        # Цветность
        incoming_colors = set(data.get("colorOptions", []))
        existing_color_settings = CompanyColorSetting.objects.filter(
            company=company
        ).select_related("color")
        for setting in existing_color_settings:
            if setting.color.name not in incoming_colors:
                setting.delete()
        for name in incoming_colors:
            col = get_object_or_404(ColorCoefficient, name=name)
            CompanyColorSetting.objects.update_or_create(
                company=company, color=col, defaults={"price": Decimal(0)}
            )

        # Доставка
        incoming_deliveries = set(data.get("deliveryOptions", []))
        existing_delivery_settings = CompanyDeliverySetting.objects.filter(
            company=company
        ).select_related("delivery")
        for setting in existing_delivery_settings:
            if setting.delivery.name not in incoming_deliveries:
                setting.delete()
        for name in incoming_deliveries:
            d = get_object_or_404(DeliveryOption, name=name)
            CompanyDeliverySetting.objects.update_or_create(
                company=company, delivery=d, defaults={"price": Decimal(0)}
            )

        return Response({"detail": "updated"})
