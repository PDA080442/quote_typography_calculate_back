from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from drf_spectacular.utils import extend_schema, OpenApiResponse
from django.shortcuts import get_object_or_404

from catalogue.models import Format, Paper, ColorCoefficient, Finishing, DeliveryOption
from users.models import CompanyProfile
from .serializers import DirectoryOptionsSerializer, CompanySelectionSerializer


class DirectoryOptionsAPIView(APIView):
    permission_classes = (AllowAny,)

    @extend_schema(tags=["Directory"], responses={200: DirectoryOptionsSerializer})
    def get(self, request):
        data = {
            "formats": [
                {"code": f.code, "name": getattr(f, "name", f.code)}
                for f in Format.objects.all()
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
    permission_classes = (IsAuthenticated,)

    @extend_schema(
        tags=["Directory"],
        request=CompanySelectionSerializer,
        responses={200: OpenApiResponse(description="Company assortment updated")},
    )
    def post(self, request):
        user = request.user
        if not hasattr(user, "company_profile"):
            return Response({"detail": "Not a company user"}, status=400)
        company = user.company_profile
        serializer = CompanySelectionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(company_slug=company.slug)
        return Response({"detail": "updated"})
