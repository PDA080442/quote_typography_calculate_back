from django.urls import path
from .views import CompanyDirectorySettingsAPIView, CompanyPriceSettingsAPIView

app_name = "company"

urlpatterns = [
    path(
        "directory-settings/",
        CompanyDirectorySettingsAPIView.as_view(),
        name="directory-settings",
    ),
    path(
        "price-settings/", CompanyPriceSettingsAPIView.as_view(), name="price-settings"
    ),
]
