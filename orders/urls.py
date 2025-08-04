from django.urls import path
from .views import QuoteOptionsAPIView, QuoteCreateAPIView, QuoteCalculateAPIView

app_name = "orders"

urlpatterns = [
    path("options/", QuoteOptionsAPIView.as_view(), name="quote-options"),
    path("quote/", QuoteCreateAPIView.as_view(), name="quote-create"),
    path(
        "quote/<int:quote_id>/calculate/",
        QuoteCalculateAPIView.as_view(),
        name="quote-calculate",
    ),
]
