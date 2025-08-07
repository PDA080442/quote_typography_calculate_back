from uuid import uuid4
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from rest_framework import status
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema

from .models import QuoteLink
from .serializers import (
    QuoteLinkSerializer,
    QuoteLinkOptionsSerializer,
    QuoteLinkUseSerializer,
)
from orders.serializers import QuoteCreateSerializer, QuoteCreateResponseSerializer
from users.models import CompanyProfile


class QuoteLinkCreateAPIView(APIView):
    permission_classes = (AllowAny,)

    @extend_schema(
        tags=["Quote Link"],
        responses={201: QuoteLinkSerializer},
        description="POST /quote/links/ — сгенерировать новую уникальную ссылку",
    )
    def post(self, request):
        # Генерируем настоящий UUID и сохраняем его в поле token
        token = uuid4()
        link = QuoteLink.objects.create(token=token)
        return Response(QuoteLinkSerializer(link).data, status=status.HTTP_201_CREATED)



class QuoteLinkOptionsAPIView(APIView):
    permission_classes = (AllowAny,)

    @extend_schema(
        tags=["Quote Link"],
        responses={200: QuoteLinkOptionsSerializer},
        description="GET  /quote/links/{token}/ — получить token + опции котировки",
    )
    def get(self, request, token):
        link = get_object_or_404(QuoteLink, token=token)
        if link.is_expired():
            return Response({"detail": "Ссылка устарела"}, status=status.HTTP_410_GONE)
        return Response(QuoteLinkOptionsSerializer(link).data)


class QuoteLinkUseAPIView(APIView):
    permission_classes = (AllowAny,)

    @extend_schema(
        tags=["Quote Link"],
        request=QuoteLinkUseSerializer,
        responses={201: QuoteCreateResponseSerializer},
        description="POST /quote/links/use/ — передать token и параметры, чтобы создать котировку",
    )
    def post(self, request):
        # сначала валидирует token + все поля котировки
        use_ser = QuoteLinkUseSerializer(data=request.data)
        use_ser.is_valid(raise_exception=True)
        token = use_ser.validated_data.pop("token")

        link = get_object_or_404(QuoteLink, token=token)
        if link.is_expired():
            return Response({"detail": "Ссылка устарела"}, status=status.HTTP_410_GONE)

        # передаёт оставшиеся поля в стандартный сериализатор
        company = CompanyProfile.objects.first()
        quote_ser = QuoteCreateSerializer(
            data=use_ser.validated_data, context={"company": company}
        )
        quote_ser.is_valid(raise_exception=True)
        order = quote_ser.save()

        return Response(
            QuoteCreateResponseSerializer({"id": str(order.id)}).data,
            status=status.HTTP_201_CREATED,
        )
