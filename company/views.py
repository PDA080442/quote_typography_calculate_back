from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from rest_framework import status
from drf_spectacular.utils import extend_schema, OpenApiResponse

from users.models import CompanyProfile
from .serializers import CompanySettingsSerializer


class CompanyDirectorySettingsAPIView(APIView):
    permission_classes = (AllowAny,)

    @extend_schema(
        tags=["Company"],
        responses={200: CompanySettingsSerializer},
        description=(
            "Получить текущие переопределённые цены для компании. "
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
        # Передаёт сам объект company — сериалайзер соберёт текущие override-цены
        serializer = CompanySettingsSerializer(instance=company)
        return Response(serializer.data, status=status.HTTP_200_OK)


class CompanyPriceSettingsAPIView(APIView):
    permission_classes = (AllowAny,)

    @extend_schema(
        tags=["Company"],
        request=CompanySettingsSerializer,
        responses={200: OpenApiResponse(description="Настройки сохранены")},
        description=(
            "Обновить или задать переопределённые цены по категориям для компании."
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
        serializer.save(company=company)
        return Response({"detail": "saved"}, status=status.HTTP_200_OK)
