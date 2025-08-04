from django.db import migrations

DEFAULT_EXPR = (
    "(base_price + color_cost + paper_cost + finish_cost) * quantity + delivery_cost"
)


def set_default_formula(apps, schema_editor):
    CompanyProfile = apps.get_model("users", "CompanyProfile")
    Formula = apps.get_model("formula", "Formula")
    for company in CompanyProfile.objects.all():
        Formula.objects.update_or_create(
            company=company, defaults={"expression": DEFAULT_EXPR}
        )


class Migration(migrations.Migration):

    dependencies = [
        ("formula", "0002_alter_formula_options_alter_formula_company"),
        ("users", "0003_alter_companyprofile_options_companyprofile_colors_and_more"),
    ]

    operations = [
        migrations.RunPython(
            set_default_formula, reverse_code=migrations.RunPython.noop
        ),
    ]
