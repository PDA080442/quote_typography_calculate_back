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

        # Для выбранных опций создаём настройки с ценой 0 (чтобы потом GET панели их видел)
        for code in data.get("formats", []):
            fmt = get_object_or_404(Format, code=code)
            CompanyFormatSetting.objects.update_or_create(
                company=company, format=fmt, defaults={"price": Decimal(0)}
            )

        for name in data.get("papers", []):
            pap = get_object_or_404(Paper, name=name)
            CompanyPaperSetting.objects.update_or_create(
                company=company, paper=pap, defaults={"price": Decimal(0)}
            )

        for name in data.get("finishings", []):
            fin = get_object_or_404(Finishing, name=name)
            CompanyFinishingSetting.objects.update_or_create(
                company=company, finishing=fin, defaults={"price": Decimal(0)}
            )

        # Принятое имя поля в сериализаторе: color_options
        for name in data.get("color_options", []):
            col = get_object_or_404(ColorCoefficient, name=name)
            CompanyColorSetting.objects.update_or_create(
                company=company, color=col, defaults={"price": Decimal(0)}
            )

        # Принятое имя поля в сериализаторе: delivery_options
        for name in data.get("delivery_options", []):
            d = get_object_or_404(DeliveryOption, name=name)
            CompanyDeliverySetting.objects.update_or_create(
                company=company, delivery=d, defaults={"price": Decimal(0)}
            )

        return Response({"detail": "updated"})
