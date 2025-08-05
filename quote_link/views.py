from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from rest_framework import status
from django.shortcuts import get_object_or_404

from .models import QuoteLink
from .serializers import QuoteLinkOptionsSerializer
from users.models import CompanyProfile
from orders.serializers import QuoteCreateSerializer, QuoteCreateResponseSerializer


class QuoteLinkAPIView(APIView):
    """
    Получение и использование уникальной ссылки для создания котировки.
    GET возвращает справочные опции
    POST принимает данные заявки, создаёт PrintOrder и возвращает его id
    """

    permission_classes = (AllowAny,)

    def get(self, request, token):
        # Находит ссылку по UUID-токену и проверяет не истекла ли она
        link = get_object_or_404(QuoteLink, token=token)
        if link.is_expired():
            return Response({"detail": "Ссылка устарела"}, status=status.HTTP_410_GONE)

        # Сериализует сам объект ссылки + опции котировки
        serializer = QuoteLinkOptionsSerializer(link)
        return Response(serializer.data)

    def post(self, request, token):
        # Находит ссылку по UUID-токену и проверяет её актуальность
        link = get_object_or_404(QuoteLink, token=token)
        if link.is_expired():
            return Response({"detail": "Ссылка устарела"}, status=status.HTTP_410_GONE)

        # Создаёт котировку, передаём тот же company в контексте
        company = CompanyProfile.objects.first()
        serializer = QuoteCreateSerializer(
            data=request.data, context={"company": company}
        )
        serializer.is_valid(raise_exception=True)
        order = serializer.save()

        # Отдаёт только ID созданного заказа
        resp = QuoteCreateResponseSerializer({"id": str(order.id)})
        return Response(resp.data, status=status.HTTP_201_CREATED)
