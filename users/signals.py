import uuid
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils.text import slugify

from .models import User, CompanyProfile


@receiver(post_save, sender=User)
def create_company_profile(sender, instance, created, **kwargs):
    if created and instance.role == "company":
        base_slug = slugify(instance.username)
        slug = base_slug
        counter = 1
        while CompanyProfile.objects.filter(slug=slug).exists():
            slug = f"{base_slug}-{counter}"
            counter += 1

        CompanyProfile.objects.create(user=instance, name=instance.username, slug=slug)
