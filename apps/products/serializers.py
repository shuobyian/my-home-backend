from rest_framework import serializers

from apps.common.fields import CsvSafeNameField, FiniteFloatField, Int32Field, NumberField
from apps.products.models import Category, CraftingCurrency, Material, Product, Tool

# 재료 수량 상한 (현실적인 값만 받는다). 저장할 합계가 정수 컬럼 범위를 넘으면 결과 저장 시 따로 400으로 막는다.
MAX_MATERIAL_COUNT = 1_000_000


class MaterialInputSerializer(serializers.Serializer):
    name = CsvSafeNameField()
    basic = serializers.BooleanField()
    count = FiniteFloatField(max_value=MAX_MATERIAL_COUNT)

    def validate_count(self, value):
        if value <= 0:
            raise serializers.ValidationError("수량은 0보다 커야 합니다.")
        return value


class ProductInputSerializer(serializers.Serializer):
    name = CsvSafeNameField()
    level = Int32Field()
    craftingPrice = Int32Field(source="crafting_price")
    craftingCurrency = serializers.ChoiceField(
        source="crafting_currency", choices=CraftingCurrency.choices, default=CraftingCurrency.GOLD
    )
    tool = serializers.ChoiceField(choices=Tool.choices)
    category = serializers.ChoiceField(choices=Category.choices, default=Category.NORMAL)
    craftable = serializers.BooleanField(default=True)
    materials = MaterialInputSerializer(many=True)


class ProductUpdateSerializer(serializers.Serializer):
    """PUT /product — 보낸 필드만 수정하고, 재료 목록은 통째로 교체한다."""

    id = Int32Field()
    name = CsvSafeNameField(required=False)
    level = Int32Field(required=False)
    craftingPrice = Int32Field(source="crafting_price", required=False)
    craftingCurrency = serializers.ChoiceField(
        source="crafting_currency", choices=CraftingCurrency.choices, required=False
    )
    tool = serializers.ChoiceField(choices=Tool.choices, required=False)
    category = serializers.ChoiceField(choices=Category.choices, required=False)
    craftable = serializers.BooleanField(required=False)
    materials = MaterialInputSerializer(many=True)


class ProductCraftableSerializer(serializers.Serializer):
    """PATCH /product/craftable — 제작 가능 여부만 바꾼다. 재료·결과는 건드리지 않는다."""

    id = Int32Field()
    craftable = serializers.BooleanField()


class ProductBulkCreateSerializer(serializers.Serializer):
    """POST /product/all 본문. 각 물품은 services.bulk_create_products에서 새로 추가할 것만 검증한다."""

    products = serializers.ListField(child=serializers.DictField())


class ProductIdsSerializer(serializers.Serializer):
    """DELETE /product 본문. 프론트엔드는 {"ids": [...]}를, 기존 API 문서는 [...]를 보낸다."""

    ids = serializers.ListField(child=Int32Field())

    def to_internal_value(self, data):
        if isinstance(data, list):
            data = {"ids": data}
        return super().to_internal_value(data)


class MaterialSerializer(serializers.ModelSerializer):
    product_id = serializers.IntegerField(read_only=True)
    count = NumberField()

    class Meta:
        model = Material
        fields = ["id", "product_id", "name", "basic", "count"]


class ProductSerializer(serializers.ModelSerializer):
    craftingPrice = serializers.IntegerField(source="crafting_price")
    craftingCurrency = serializers.CharField(source="crafting_currency")
    materials = MaterialSerializer(many=True, read_only=True)

    class Meta:
        model = Product
        fields = [
            "id",
            "name",
            "level",
            "craftingPrice",
            "craftingCurrency",
            "tool",
            "category",
            "craftable",
            "materials",
        ]
