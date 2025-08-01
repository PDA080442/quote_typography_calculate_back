from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    ROLE_CHOICES = [
        ("company", "Company"),
        ("client", "Client"),
    ]
    role = models.CharField(max_length=10, choices=ROLE_CHOICES)

    def __str__(self):
        return self.username


class CompanyProfile(models.Model):
    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name="company_profile"
    )
    name = models.CharField(max_length=255)
    slug = models.SlugField(unique=True)

    formats = models.ManyToManyField(
        "catalogue.Format", blank=True, related_name="companies"
    )
    papers = models.ManyToManyField(
        "catalogue.Paper", blank=True, related_name="companies"
    )
    colors = models.ManyToManyField(
        "catalogue.ColorCoefficient", blank=True, related_name="companies"
    )
    finishings = models.ManyToManyField(
        "catalogue.Finishing", blank=True, related_name="companies"
    )
    delivery_options = models.ManyToManyField(
        "catalogue.DeliveryOption", blank=True, related_name="companies"
    )

    class Meta:
        verbose_name = "Company Profile"
        verbose_name_plural = "Company Profiles"

    def __str__(self):
        return self.name
