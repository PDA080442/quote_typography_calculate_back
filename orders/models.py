from django.db import models
from users.models import ClientProfile, CompanyProfile
from catalogue.models import Format, Paper, ColorCoefficient, Finishing, DeliveryOption


class PrintOrder(models.Model):
    client = models.ForeignKey(
        ClientProfile, null=True, blank=True, on_delete=models.SET_NULL
    )
    company = models.ForeignKey(CompanyProfile, on_delete=models.CASCADE)
    format = models.ForeignKey(Format, on_delete=models.PROTECT)
    paper = models.ForeignKey(Paper, on_delete=models.PROTECT)
    color = models.ForeignKey(ColorCoefficient, on_delete=models.PROTECT)
    quantity = models.PositiveIntegerField()
    finishing = models.ManyToManyField(Finishing, blank=True)
    delivery = models.ForeignKey(DeliveryOption, on_delete=models.PROTECT)
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)


class PriceBreakdown(models.Model):
    order = models.OneToOneField(
        PrintOrder, on_delete=models.CASCADE, related_name="breakdown"
    )
    format_cost = models.DecimalField(max_digits=10, decimal_places=2)
    paper_cost = models.DecimalField(max_digits=10, decimal_places=2)
    color_cost = models.DecimalField(max_digits=10, decimal_places=2)
    finishing_cost = models.DecimalField(max_digits=10, decimal_places=2)
    delivery_cost = models.DecimalField(max_digits=10, decimal_places=2)
    total = models.DecimalField(max_digits=12, decimal_places=2)
