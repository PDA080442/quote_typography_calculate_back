from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from rest_framework import status
from drf_spectacular.utils import extend_schema, OpenApiResponse

from catalogue.models import Format, Paper, ColorCoefficient, Finishing, DeliveryOption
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
        # Собирает все справочные варианты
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

        company = CompanyProfile.objects.first()
        if not company:
            return Response(
                {
                    "detail": "Профиль компании не найден. Создайте хотя бы одну компанию."
                },
                status=status.HTTP_400_BAD_REQUEST,
            )
        serializer.save(company=company)
        return Response({"detail": "updated"})
