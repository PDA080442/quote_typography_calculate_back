from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from rest_framework import status
from drf_spectacular.utils import extend_schema, OpenApiResponse, OpenApiExample

from users.models import CompanyProfile

DEFAULT_FORMULA = (
    "(base_price + color_cost + paper_cost + finish_cost) * quantity + delivery_cost"
)
DEFAULT_DESCRIPTION_LINES = [
    "The cost is calculated as (base_price + color_cost + paper_cost + finish_cost) * quantity + delivery_cost.",
    "base_price — price for format.",
    "color_cost — price for chrome.",
    "paper_cost — price for paper type.",
    "finish_cost — sum of selected finishings.",
    "quantity — price for quantity.",
    "delivery_cost — price for delivery.",
]


class CurrentFormulaAPIView(APIView):
    permission_classes = (AllowAny,)

    @extend_schema(
        tags=["Formula"],
        responses={
            200: {
                "type": "object",
                "properties": {
                    "formula": {
                        "type": "string",
                        "description": "Строковое выражение формулы",
                    },
                    "description": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Пошаговое текстовое описание формулы",
                    },
                },
            }
        },
        examples=[
            OpenApiExample(
                "Пример ответа",
                summary="Формула с описанием по строкам",
                value={
                    "formula": DEFAULT_FORMULA,
                    "description": DEFAULT_DESCRIPTION_LINES,
                },
                response_only=True,
            )
        ],
        description=(
            "Получить формулу расчёта итоговой цены и её описание по строкам. "
            "Можно указать конкретную компанию через query-параметр company=slug`."
        ),
    )
    def get(self, request):
        slug = request.query_params.get("company")
        if slug:
            company = CompanyProfile.objects.filter(slug=slug).first()
        else:
            company = CompanyProfile.objects.first()

        if not company:
            return Response(
                {"detail": "Профиль компании не найден."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        formula_obj = getattr(company, "formula", None)
        if formula_obj and formula_obj.expression and formula_obj.expression.strip():
            formula = formula_obj.expression
        else:
            formula = DEFAULT_FORMULA

        return Response(
            {
                "formula": formula,
                "description": DEFAULT_DESCRIPTION_LINES,
            }
        )