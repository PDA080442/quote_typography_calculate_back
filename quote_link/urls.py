from django.urls import path
from .views import QuoteLinkCreateAPIView, QuoteLinkAPIView

app_name = "quote_link"

urlpatterns = [
    # 1) генерация новой ссылки
    path("links/", QuoteLinkCreateAPIView.as_view(), name="quote-link-create"),
    # 2) работа с уже существующей ссылкой
    path("<uuid:token>/", QuoteLinkAPIView.as_view(), name="quote-link"),
]
