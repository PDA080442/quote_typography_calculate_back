from rest_framework import serializers
from decimal import Decimal, InvalidOperation
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema_serializer, OpenApiExample

from .models import PrintOrder
from users.models import CompanyProfile
from catalogue.models import (
    CompanyFormatSetting,
    CompanyPaperSetting,
    CompanyColorSetting,
    CompanyFinishingSetting,
    CompanyDeliverySetting,
    Format,
    Paper,
    ColorCoefficient,
    DeliveryOption,
    Finishing,
)


def _fmt_decimal(d: Decimal) -> str:
    """
    Преобразует Decimal в компактную строку без лишних нулей, например: 150.00 -> 150
    """
    if d is None:
        return "0"
    if d == d.quantize(1):
        return str(int(d))
    return format(d.normalize(), "f")


def _parse_decimal(raw: str) -> Decimal | None:
    """
    Пытается преобразовать строку raw в Decimal.
    Возвращает None, если преобразование не удалось.
    """
    try:
        return Decimal(str(raw))
    except (InvalidOperation, TypeError):
        return None


def _find_override_by_price(company, model, price_field, price: Decimal):
    """
    Ищет override-запись по заданной цене.
    Возвращает объект модели или None.
    """
    return model.objects.filter(company=company, **{price_field: price}).first()


def _find_catalog_by_price(model, price_field, price: Decimal):
    """
    Ищет элемент каталога по заданной цене.
    Если не найдено, возвращает первый элемент каталога.
    """
    obj = model.objects.filter(**{price_field: price}).first()
    return obj if obj else model.objects.first()


def _resolve_component(
    raw: str,
    company,
    OverrideModel,
    CatalogModel,
    lookup_field: str,
    catalog_price_field: str,
    override_price_field: str = "price",
) -> tuple[Decimal, object]:
    """
    Универсальный метод для получения цены и связанного объекта:
    1) Если raw как Decimal:
       - сначала ищет override-запись по цене,
       - затем в каталоге по полю цен,
       - иначе берёт первый элемент каталога.
    2) Если raw не число:
       - ищет override-запись по lookup_field,
       - иначе берёт элемент каталога по lookup_field.
    Возвращает кортеж (price, связанный объект).
    """
    # путь для числового ввода
    dec = _parse_decimal(raw)
    if dec is not None:
        setting = _find_override_by_price(
            company, OverrideModel, override_price_field, dec
        )
        if setting:
            return setting.price, getattr(setting, lookup_field)
        catalog_obj = _find_catalog_by_price(CatalogModel, catalog_price_field, dec)
        return dec, catalog_obj

    # путь для текстового ввода (код или название)
    key = raw.strip()
    try:
        setting = OverrideModel.objects.get(company=company, **{lookup_field: key})
        return setting.price, getattr(setting, lookup_field)
    except OverrideModel.DoesNotExist:
        catalog_obj = get_object_or_404(CatalogModel, **{lookup_field: key})
        return getattr(catalog_obj, catalog_price_field), catalog_obj


class PrintOrderSerializer(serializers.ModelSerializer):
    class Meta:
        model = PrintOrder
        # Список полей, возвращаемых API
        fields = [
            "id",
            "company",
            "format",
            "paper",
            "color",
            "quantity",
            "finishing",
            "delivery",
            "address",
            "comment",
            "total_price",
            "price_breakdown",
            "created_at",
        ]
        # Эти поля нельзя изменить через запросы
        read_only_fields = ["total_price", "price_breakdown", "created_at"]


@extend_schema_serializer(
    component_name="QuoteOptions",
    examples=[
        OpenApiExample(
            "Example quote options",
            summary="Пример справочных опций с ценами",
            value={
                "formats": [{"name": "A4", "price": "150"}],
                "papers": [{"name": "офсетная 80 г/кв. м", "price": "12"}],
                "colorOptions": [{"name": "4+4", "price": "50"}],
                "finishings": [{"name": "ламинация", "price": "7"}],
                "deliveryOptions": [{"name": "Курьер", "price": "220"}],
            },
            response_only=True,
        )
    ],
)
class QuoteOptionsSerializer(serializers.Serializer):
    formats = serializers.ListSerializer(
        child=serializers.DictField(), help_text="Форматы с кодами и ценами"
    )
    papers = serializers.ListSerializer(
        child=serializers.DictField(), help_text="Типы бумаги с названиями и ценами"
    )
    colorOptions = serializers.ListSerializer(
        child=serializers.DictField(), help_text="Цветности с ценами"
    )
    finishings = serializers.ListSerializer(
        child=serializers.DictField(), help_text="Варианты финишинга с ценами"
    )
    deliveryOptions = serializers.ListSerializer(
        child=serializers.DictField(), help_text="Способы доставки с ценами"
    )


@extend_schema_serializer(
    component_name="QuoteCreateRequest",
    examples=[
        OpenApiExample(
            "Example request",
            summary="Запрос на создание котировки с передачей цен напрямую",
            value={
                "format": "150",
                "color": "50",
                "paper": "12",
                "quantity": 1000,
                "finishing": "7,5",
                "delivery": "220",
                "address": "ул. Примерная, 10",
                "comment": "Нужно срочно",
            },
            request_only=True,
        )
    ],
)
class QuoteCreateSerializer(serializers.Serializer):
    format = serializers.CharField(help_text="Базовая цена формата или его код")
    color = serializers.CharField(help_text="Цена цветности или ее название")
    paper = serializers.CharField(help_text="Цена бумаги или ее название")
    quantity = serializers.IntegerField(min_value=1, help_text="Тираж заказа")
    finishing = serializers.CharField(
        required=False,
        allow_blank=True,
        help_text="Цена финишинга или список цен через запятую",
    )
    delivery = serializers.CharField(help_text="Цена доставки или название способа")
    address = serializers.CharField(help_text="Адрес доставки/получения")
    comment = serializers.CharField(
        required=False, allow_blank=True, help_text="Комментарий клиента"
    )

    def _calculate_breakdown(self, validated_data):
        """
        Считает стоимость по всем компонентам и возвращает словарь разбивки и объекты для сохранения.
        """
        company = self.context.get("company") or CompanyProfile.objects.first()
        if not company:
            raise serializers.ValidationError("Профиль компании не найден.")

        q = validated_data
        # получает цену и объект формата
        base_price, fmt_obj = _resolve_component(
            q["format"], company, CompanyFormatSetting, Format, "code", "base_price"
        )
        # цветность
        color_cost, color_obj = _resolve_component(
            q["color"], company, CompanyColorSetting, ColorCoefficient, "name", "value"
        )
        # бумага
        paper_cost, paper_obj = _resolve_component(
            q["paper"], company, CompanyPaperSetting, Paper, "name", "price_per_unit"
        )
        # доставка
        delivery_cost, delivery_obj = _resolve_component(
            q["delivery"],
            company,
            CompanyDeliverySetting,
            DeliveryOption,
            "name",
            "price",
        )
        # финишинг (несколько цен через запятую)
        finish_cost = Decimal(0)
        finishing_objs = []
        for part in filter(
            None, (p.strip() for p in q.get("finishing", "").split(","))
        ):
            price, obj = _resolve_component(
                part, company, CompanyFinishingSetting, Finishing, "name", "price"
            )
            finish_cost += price
            if obj:
                finishing_objs.append(obj)

        quantity = q["quantity"]
        subtotal = base_price + color_cost + paper_cost + finish_cost
        total = subtotal * quantity + delivery_cost

        breakdown = {
            "formatCost": _fmt_decimal(base_price),
            "colorCost": _fmt_decimal(color_cost),
            "paperCost": _fmt_decimal(paper_cost),
            "finishingCost": _fmt_decimal(finish_cost),
            "deliveryCost": _fmt_decimal(delivery_cost),
            "total": _fmt_decimal(total),
        }

        return {
            "breakdown": breakdown,
            "objects": {
                "format": fmt_obj,
                "color": color_obj,
                "paper": paper_obj,
                "delivery": delivery_obj,
                "finishing": finishing_objs,
            },
            "total": total,
        }

    def create(self, validated_data):
        """
        Создает запись PrintOrder на основе рассчитанной стоимости и объектов.
        """
        data = self._calculate_breakdown(validated_data)
        breakdown = data["breakdown"]
        objs = data["objects"]

        order = PrintOrder.objects.create(
            company=self.context.get("company") or CompanyProfile.objects.first(),
            format=objs["format"],
            paper=objs["paper"],
            color=objs["color"],
            quantity=validated_data["quantity"],
            delivery=objs["delivery"],
            address=validated_data.get("address", ""),
            comment=validated_data.get("comment", ""),
            total_price=data["total"],
            price_breakdown=breakdown,
        )
        if objs["finishing"]:
            order.finishing.set(objs["finishing"])
        return order


@extend_schema_serializer(
    component_name="PriceBreakdown",
    examples=[
        OpenApiExample(
            "Example breakdown",
            summary="Пример разбивки final_price",
            value={
                "formatCost": "150",
                "colorCost": "50",
                "paperCost": "12",
                "finishingCost": "7",
                "deliveryCost": "220",
                "total": "219220",
            },
            response_only=True,
        )
    ],
)
class PriceBreakdownSerializer(serializers.Serializer):
    formatCost = serializers.DecimalField(max_digits=14, decimal_places=2)
    colorCost = serializers.DecimalField(max_digits=14, decimal_places=2)
    paperCost = serializers.DecimalField(max_digits=14, decimal_places=2)
    finishingCost = serializers.DecimalField(max_digits=14, decimal_places=2)
    deliveryCost = serializers.DecimalField(max_digits=14, decimal_places=2)
    total = serializers.DecimalField(max_digits=16, decimal_places=2)


@extend_schema_serializer(
    component_name="QuoteCreateResponse",
    examples=[
        OpenApiExample(
            "Example response",
            summary="Ответ с id созданной котировки",
            value={"id": "123e4567-e89b-12d3-a456-426614174000"},
            response_only=True,
        )
    ],
)
class QuoteCreateResponseSerializer(serializers.Serializer):
    id = serializers.CharField()
