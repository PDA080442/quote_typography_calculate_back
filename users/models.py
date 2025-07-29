from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    ROLE_CHOICES = [
        ("company", "Company"),
        ("client", "Client"),
    ]
    role = models.CharField(max_length=10, choices=ROLE_CHOICES)


class CompanyProfile(models.Model):
    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name="company_profile"
    )
    name = models.CharField(max_length=255)
    slug = models.SlugField(unique=True)


class ClientProfile(models.Model):
    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name="client_profile"
    )
    phone = models.CharField(max_length=30, blank=True)
