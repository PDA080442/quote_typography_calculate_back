from django.urls import path
from .views import DirectoryOptionsAPIView, CompanySelectAPIView

app_name = "directory"

urlpatterns = [
    path("options/", DirectoryOptionsAPIView.as_view(), name="options"),
    path("select/<slug:slug>/", CompanySelectAPIView.as_view(), name="select"),
]
