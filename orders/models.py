from django.db import models
from django.contrib.auth import get_user_model
from catalogue.models import Format, Paper, ColorCoefficient, Finishing, DeliveryOption

User = get_user_model()


class PrintOrder(models.Model):
    # автор-менеджер внутри системы
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_orders",
    )

    # поля клиента (анонимно)
    client_name = models.CharField(max_length=255, blank=True)
    client_email = models.EmailField(blank=True)
    client_phone = models.CharField(max_length=30, blank=True)

    company = models.ForeignKey("users.CompanyProfile", on_delete=models.CASCADE)
    format = models.ForeignKey(Format, on_delete=models.PROTECT)
    paper = models.ForeignKey(Paper, on_delete=models.PROTECT)
    color = models.ForeignKey(ColorCoefficient, on_delete=models.PROTECT)
    quantity = models.PositiveIntegerField()
    finishing = models.ManyToManyField(Finishing, blank=True)
    delivery = models.ForeignKey(DeliveryOption, on_delete=models.PROTECT)
    address = models.TextField(blank=True)
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    # результат расчёта
    total_price = models.DecimalField(
        max_digits=14, decimal_places=2, null=True, blank=True
    )
    price_breakdown = models.JSONField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
