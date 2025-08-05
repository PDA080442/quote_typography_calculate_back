from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from rest_framework import status
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema, OpenApiResponse

from users.models import CompanyProfile
from .serializers import (
    QuoteOptionsSerializer,
    QuoteCreateSerializer,
    PriceBreakdownSerializer,
    QuoteCreateResponseSerializer,
)
from .models import PrintOrder
from catalogue.models import (
    CompanyFormatSetting,
    CompanyPaperSetting,
    CompanyColorSetting,
    CompanyFinishingSetting,
    CompanyDeliverySetting,
)


class QuoteOptionsAPIView(APIView):
    permission_classes = (AllowAny,)

    @extend_schema(
        tags=["Quote"],
        responses={200: QuoteOptionsSerializer},
        description="Получить справочные опции (override) с текущими ценами для первой компании.",
    )
    def get(self, request):
        # Берёт первую компанию и возвращает её доступные override-настройки с ценами
        company = CompanyProfile.objects.first()
        if not company:
            return Response(
                {"detail": "Компания не найдена."}, status=status.HTTP_400_BAD_REQUEST
            )

        def serialize_override(qs, related_field_name):
            arr = []
            for setting in qs.all():
                target = getattr(setting, related_field_name)
                name = getattr(target, "code", None) or getattr(target, "name", None)
                price = getattr(setting, "price")
                # Приводии Decimal к строке (без явных .00 если целое)
                price_str = str(
                    price.normalize() if hasattr(price, "normalize") else price
                )
                arr.append({"name": name, "price": price_str})
            return arr

        data = {
            "formats": serialize_override(company.format_settings, "format"),
            "papers": serialize_override(company.paper_settings, "paper"),
            "colorOptions": serialize_override(company.color_settings, "color"),
            "finishings": serialize_override(company.finishing_settings, "finishing"),
            "deliveryOptions": serialize_override(
                company.delivery_settings, "delivery"
            ),
        }
        return Response(QuoteOptionsSerializer(data).data)


class QuoteCreateAPIView(APIView):
    permission_classes = (AllowAny,)

    @extend_schema(
        tags=["Quote"],
        request=QuoteCreateSerializer,
        responses={201: QuoteCreateResponseSerializer},
        description="Создать котировку: расчёт по фиксированной формуле и сохранение заказа.",
    )
    def post(self, request):
        serializer = QuoteCreateSerializer(
            data=request.data, context={"company": CompanyProfile.objects.first()}
        )
        serializer.is_valid(raise_exception=True)
        order = serializer.save()

        # Ответ только с id созданной котировки
        resp = QuoteCreateResponseSerializer({"id": str(order.id)})
        return Response(resp.data, status=status.HTTP_201_CREATED)


class QuoteCalculateAPIView(APIView):
    permission_classes = (AllowAny,)

    @extend_schema(
        tags=["Quote"],
        responses={200: PriceBreakdownSerializer},
        description="Получить ранее сохранённую разбивку и итог по котировке.",
    )
    def get(self, request, quote_id):
        order = get_object_or_404(PrintOrder, pk=quote_id)
        breakdown = order.price_breakdown or {}
        return Response(PriceBreakdownSerializer(breakdown).data)


class QuoteRetrieveAPIView(QuoteCalculateAPIView):
    pass
