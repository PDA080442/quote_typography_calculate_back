from rest_framework import status, generics
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from drf_spectacular.utils import extend_schema, OpenApiResponse

from .serializers import (
    SignUpSerializer,
    SignInSerializer,
    LogoutSerializer,
)


@extend_schema(
    tags=["Auth"], request=SignUpSerializer, responses={201: SignUpSerializer}
)
class SignUpAPIView(generics.CreateAPIView):
    permission_classes = (AllowAny,)
    serializer_class = SignUpSerializer


@extend_schema(
    tags=["Auth"], request=SignInSerializer, responses={200: OpenApiResponse}
)
class SignInAPIView(generics.CreateAPIView):
    permission_classes = (AllowAny,)
    serializer_class = SignInSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(
            data=request.data, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        tokens = serializer.save()
        return Response(tokens, status=status.HTTP_200_OK)


@extend_schema(
    tags=["Auth"], request=LogoutSerializer, responses={200: OpenApiResponse}
)
class LogoutAPIView(generics.CreateAPIView):
    permission_classes = (IsAuthenticated,)
    serializer_class = LogoutSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        result = serializer.save()
        return Response(result, status=status.HTTP_200_OK)
