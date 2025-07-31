from rest_framework import serializers
from catalogue.models import Format, Paper, ColorCoefficient, Finishing, DeliveryOption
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

    def save(self, company_slug):
        company = get_object_or_404(CompanyProfile, slug=company_slug)

        if "formats" in self.validated_data:
            qs = Format.objects.filter(code__in=self.validated_data["formats"])
            company.formats.set(qs)
        if "papers" in self.validated_data:
            qs = Paper.objects.filter(name__in=self.validated_data["papers"])
            company.papers.set(qs)
        if "finishings" in self.validated_data:
            qs = Finishing.objects.filter(name__in=self.validated_data["finishings"])
            company.finishings.set(qs)
        if "colorOptions" in self.validated_data:
            qs = ColorCoefficient.objects.filter(
                name__in=self.validated_data["colorOptions"]
            )
            company.colors.set(qs)
        if "deliveryOptions" in self.validated_data:
            qs = DeliveryOption.objects.filter(
                name__in=self.validated_data["deliveryOptions"]
            )
            company.delivery_options.set(qs)

        company.save()
        return company
