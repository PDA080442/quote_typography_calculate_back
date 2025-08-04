from django.db import models
from users.models import CompanyProfile


class Formula(models.Model):
    company = models.OneToOneField(
        CompanyProfile,
        on_delete=models.CASCADE,
        related_name="formula",
    )
    expression = models.TextField(
        help_text="Пример: base_price + quantity * paper_cost + color_coeff + …"
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Formula"
        verbose_name_plural = "Formulas"

    def __str__(self):
        return f"{self.company.slug}: {self.expression}"
