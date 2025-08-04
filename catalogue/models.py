from django.db import models
from users.models import CompanyProfile


class Format(models.Model):
    code = models.CharField(max_length=5, unique=True)
    name = models.CharField(max_length=100, blank=True)
    base_price = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    class Meta:
        ordering = ["code"]

    def __str__(self):
        return self.code if self.name == "" else f"{self.code} ({self.name})"


class Paper(models.Model):
    name = models.CharField(max_length=100, unique=True)
    price_per_unit = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class ColorCoefficient(models.Model):
    name = models.CharField(max_length=20, unique=True)
    value = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Finishing(models.Model):
    name = models.CharField(max_length=100, unique=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class DeliveryOption(models.Model):
    name = models.CharField(max_length=100, unique=True)
    price = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class CompanyFormatSetting(models.Model):
    company = models.ForeignKey(
        CompanyProfile, on_delete=models.CASCADE, related_name="format_settings"
    )
    format = models.ForeignKey(Format, on_delete=models.CASCADE)
    price = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        unique_together = ("company", "format")

    def __str__(self):
        return f"{self.company.slug} - {self.format.code}: {self.price}"


class CompanyPaperSetting(models.Model):
    company = models.ForeignKey(
        CompanyProfile, on_delete=models.CASCADE, related_name="paper_settings"
    )
    paper = models.ForeignKey(Paper, on_delete=models.CASCADE)
    price = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        unique_together = ("company", "paper")

    def __str__(self):
        return f"{self.company.slug} - {self.paper.name}: {self.price}"


class CompanyColorSetting(models.Model):
    company = models.ForeignKey(
        CompanyProfile, on_delete=models.CASCADE, related_name="color_settings"
    )
    color = models.ForeignKey(ColorCoefficient, on_delete=models.CASCADE)
    price = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        unique_together = ("company", "color")

    def __str__(self):
        return f"{self.company.slug} - {self.color.name}: {self.price}"


class CompanyFinishingSetting(models.Model):
    company = models.ForeignKey(
        CompanyProfile, on_delete=models.CASCADE, related_name="finishing_settings"
    )
    finishing = models.ForeignKey(Finishing, on_delete=models.CASCADE)
    price = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        unique_together = ("company", "finishing")

    def __str__(self):
        return f"{self.company.slug} - {self.finishing.name}: {self.price}"


class CompanyDeliverySetting(models.Model):
    company = models.ForeignKey(
        CompanyProfile, on_delete=models.CASCADE, related_name="delivery_settings"
    )
    delivery = models.ForeignKey(DeliveryOption, on_delete=models.CASCADE)
    price = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        unique_together = ("company", "delivery")

    def __str__(self):
        return f"{self.company.slug} - {self.delivery.name}: {self.price}"
