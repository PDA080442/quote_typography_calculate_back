from django.db import migrations
from django.contrib.auth.hashers import make_password


def create_default_company(apps, schema_editor):
    User = apps.get_model("users", "User")
    CompanyProfile = apps.get_model("users", "CompanyProfile")

    # 1) создаём (или берём существующего) "служебного" пользователя
    user, created = User.objects.get_or_create(
        username="default",
        defaults={
            "email": "default@example.com",
            # unusable_password сделает невозможным логин
            "password": make_password(None),
            "role": "company",
        },
    )
    # 2) и профиль компании для него, если ещё нет
    CompanyProfile.objects.get_or_create(
        user=user,
        defaults={
            "name": "Default Company",
            "slug": "default",
        },
    )


class Migration(migrations.Migration):
    dependencies = [
        ("users", "0003_alter_companyprofile_options_companyprofile_colors_and_more"),
    ]

    operations = [
        migrations.RunPython(
            create_default_company, reverse_code=migrations.RunPython.noop
        ),
    ]
