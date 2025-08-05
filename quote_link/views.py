from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from rest_framework import status
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema

from .models import QuoteLink
from .serializers import QuoteLinkSerializer, QuoteLinkOptionsSerializer
from orders.serializers import QuoteCreateSerializer, QuoteCreateResponseSerializer


class QuoteLinkCreateAPIView(APIView):
    permission_classes = (AllowAny,)

    @extend_schema(
        tags=["Quote Link"],
        responses={201: QuoteLinkSerializer},
        description="POST /quote/links/ — сгенерировать новую уникальную ссылку",
    )
    def post(self, request):
        link = QuoteLink.objects.create()
        return Response(QuoteLinkSerializer(link).data, status=status.HTTP_201_CREATED)


class QuoteLinkAPIView(APIView):
    permission_classes = (AllowAny,)

    @extend_schema(
        tags=["Quote Link"],
        responses={200: QuoteLinkOptionsSerializer},
        description="GET  /quote/{token}/ — получить token + опции котировки",
    )
    def get(self, request, token):
        link = get_object_or_404(QuoteLink, token=token)
        if link.is_expired():
            return Response({"detail": "Ссылка устарела"}, status=status.HTTP_410_GONE)

        return Response(QuoteLinkOptionsSerializer(link).data)

    @extend_schema(
        tags=["Quote Link"],
        request=QuoteCreateSerializer,
        responses={201: QuoteCreateResponseSerializer},
        description="POST /quote/{token}/ — создать котировку по заполненным полям",
    )
    def post(self, request, token):
        link = get_object_or_404(QuoteLink, token=token)
        if link.is_expired():
            return Response({"detail": "Ссылка устарела"}, status=status.HTTP_410_GONE)

        company = CompanyProfile.objects.first()
        serializer = QuoteCreateSerializer(
            data=request.data, context={"company": company}
        )
        serializer.is_valid(raise_exception=True)
        order = serializer.save()

        return Response(
            QuoteCreateResponseSerializer({"id": str(order.id)}).data,
            status=status.HTTP_201_CREATED,
        )
