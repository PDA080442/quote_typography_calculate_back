from django.urls import path
from .views import SignUpAPIView, SignInAPIView, LogoutAPIView

urlpatterns = [
    path("signup/", SignUpAPIView.as_view(), name="auth-signup"),
    path("signin/", SignInAPIView.as_view(), name="auth-signin"),
    path("logout/", LogoutAPIView.as_view(), name="auth-logout"),
]
