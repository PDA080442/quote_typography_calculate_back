from django.urls import path
from .views import CurrentFormulaAPIView

app_name = "formula"

urlpatterns = [
    path("current/", CurrentFormulaAPIView.as_view(), name="current-formula"),
]
