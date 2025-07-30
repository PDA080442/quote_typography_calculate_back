from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from rest_framework.validators import UniqueValidator
from rest_framework_simplejwt.tokens import RefreshToken
from drf_spectacular.utils import extend_schema_serializer, OpenApiExample

User = get_user_model()


@extend_schema_serializer(
    component_name="SignUp",
    examples=[
        OpenApiExample(
            "SignUp Request",
            summary="Регистрация компании",
            value={"email": "company@example.ru", "password": "qwerty123!"},
            request_only=True,
        )
    ],
)
class SignUpSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(
        validators=[UniqueValidator(queryset=User.objects.all())]
    )
    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = ("email", "password")

    def create(self, validated_data):
        user = User.objects.create_user(
            username=validated_data["email"],
            email=validated_data["email"],
            password=validated_data["password"],
            role="company",
        )
        return user


@extend_schema_serializer(
    component_name="SignIn",
    examples=[
        OpenApiExample(
            "SignIn Request",
            summary="Аутентификация",
            value={"email": "company@demo.com", "password": "Str0ngP@ss"},
            request_only=True,
        ),
        OpenApiExample(
            "SignIn Response",
            summary="JWT Tokens",
            value={"refresh": "…", "access": "…"},
            response_only=True,
        ),
    ],
)
class SignInSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        user = authenticate(username=attrs["email"], password=attrs["password"])
        if not user:
            raise serializers.ValidationError("Неверные учётные данные")
        self.context["user"] = user
        return attrs

    def create(self, validated_data):
        user = self.context["user"]
        refresh = RefreshToken.for_user(user)
        return {"refresh": str(refresh), "access": str(refresh.access_token)}


@extend_schema_serializer(
    component_name="Logout",
    examples=[
        OpenApiExample(
            "Logout Request",
            summary="Выход из системы",
            value={"refresh": "…"},
            request_only=True,
        ),
        OpenApiExample(
            "Logout Response",
            summary="Успешный выход",
            value={"success": "Выход выполнен"},
            response_only=True,
        ),
    ],
)
class LogoutSerializer(serializers.Serializer):
    refresh = serializers.CharField()

    def validate_refresh(self, value):
        try:
            RefreshToken(value)
        except Exception:
            raise serializers.ValidationError("Неверный refresh-токен")
        return value

    def save(self, **kwargs):
        token = RefreshToken(self.validated_data["refresh"])
        token.blacklist()
        return {"success": "Выход выполнен"}
