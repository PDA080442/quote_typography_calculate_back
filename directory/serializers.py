from rest_framework import serializers
from decimal import Decimal
from django.shortcuts import get_object_or_404

from catalogue.models import (
    Format,
    Paper,
    ColorCoefficient,
    Finishing,
    DeliveryOption,
    CompanyFormatSetting,
    CompanyPaperSetting,
    CompanyColorSetting,
    CompanyFinishingSetting,
    CompanyDeliverySetting,
)
from users.models import CompanyProfile


class SimpleOptionSerializer(serializers.Serializer):
    code = serializers.CharField()
    name = serializers.CharField()


class DirectoryOptionsSerializer(serializers.Serializer):
    formats = serializers.ListSerializer(child=SimpleOptionSerializer())
    papers = serializers.ListSerializer(child=SimpleOptionSerializer())
    finishings = serializers.ListSerializer(child=SimpleOptionSerializer())
    colorOptions = serializers.ListSerializer(child=SimpleOptionSerializer())
    deliveryOptions = serializers.ListSerializer(child=SimpleOptionSerializer())


class CompanySelectionSerializer(serializers.Serializer):
    formats = serializers.ListField(child=serializers.CharField(), required=False)
    papers = serializers.ListField(child=serializers.CharField(), required=False)
    finishings = serializers.ListField(child=serializers.CharField(), required=False)
    colorOptions = serializers.ListField(child=serializers.CharField(), required=False)
    deliveryOptions = serializers.ListField(
        child=serializers.CharField(), required=False
    )

    def save(self, company: CompanyProfile):
        """
        Синхронизирует выбор справочных опций для компании.
        Для каждой категории: удаляет снятые опции и создаёт новые с нулевой ценой.
        """
        if not hasattr(self, "validated_data"):
            raise RuntimeError("Serializer must be validated before calling save()")

        # Входной ключ -> (source модель, override модель, related_name, lookup_field)
        sync_map = {
            "formats": (Format, CompanyFormatSetting, "format", "code"),
            "papers": (Paper, CompanyPaperSetting, "paper", "name"),
            "finishings": (Finishing, CompanyFinishingSetting, "finishing", "name"),
            "colorOptions": (ColorCoefficient, CompanyColorSetting, "color", "name"),
            "deliveryOptions": (
                DeliveryOption,
                CompanyDeliverySetting,
                "delivery",
                "name",
            ),
        }

        for key, (
            source_model,
            override_model,
            related_name,
            lookup_field,
        ) in sync_map.items():
            incoming_values = set(self.validated_data.get(key, []))

            # Удаляет override-настройки, которые больше не присутствуют
            existing_settings = override_model.objects.filter(
                company=company
            ).select_related(related_name)
            for setting in existing_settings:
                target = getattr(setting, related_name)
                current_value = getattr(target, lookup_field)
                if current_value not in incoming_values:
                    setting.delete()

            # Создаёт отсутствующие с price=0
            for value in incoming_values:
                lookup_kwargs = {lookup_field: value}
                target_obj = get_object_or_404(source_model, **lookup_kwargs)
                override_model.objects.update_or_create(
                    company=company,
                    **{related_name: target_obj},
                    defaults={"price": Decimal(0)},
                )

        return company
