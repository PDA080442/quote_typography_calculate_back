from django.db import models
from users.models import CompanyProfile


class Formula(models.Model):
    company = models.OneToOneField(CompanyProfile, on_delete=models.CASCADE)
    expression = models.TextField(
        help_text="Пример: base_price + quantity * paper_cost + color_coeff + …"
    )
    updated_at = models.DateTimeField(auto_now=True)
