from django.urls import path
from .views import (
    QuoteOptionsAPIView,
    QuoteCreateAPIView,
    QuoteRetrieveAPIView,
)

app_name = "orders"

urlpatterns = [
    # GET справочные опции для клиента
    path("quotes/options/", QuoteOptionsAPIView.as_view(), name="quotes-options"),
    # POST создать котировку
    path("quotes/", QuoteCreateAPIView.as_view(), name="quotes-create"),
    # GET получить детали (разбивку + итог)
    path("quotes/<int:pk>/", QuoteRetrieveAPIView.as_view(), name="quotes-detail"),
]
