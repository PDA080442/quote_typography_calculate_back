from django.urls import path
from .views import QuoteLinkCreateAPIView, QuoteLinkOptionsAPIView, QuoteLinkUseAPIView

app_name = "quote_link"

urlpatterns = [
    # 1) POST /quote/links/ — сгенерировать новую ссылку
    path("links/", QuoteLinkCreateAPIView.as_view(), name="quote-link-create"),
    # 2) GET /quote/links/<token>/ — получить token + опции котировки
    path(
        "links/<uuid:token>/",
        QuoteLinkOptionsAPIView.as_view(),
        name="quote-link-options",
    ),
    # 3) POST /quote/links/use/ — передать token и параметры котировки
    path("links/use/", QuoteLinkUseAPIView.as_view(), name="quote-link-use"),
]
