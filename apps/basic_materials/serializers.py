from rest_framework import serializers

from apps.basic_materials.models import BasicMaterial, BasicMaterialGroup
from apps.common.fields import CsvSafeNameField, Int32Field


class BasicMaterialSerializer(serializers.ModelSerializer):
    actualPrice = serializers.IntegerField(source="actual_price", allow_null=True)

    class Meta:
        model = BasicMaterial
        fields = ["id", "name", "price", "actualPrice", "group"]


class BasicMaterialUpdateSerializer(serializers.Serializer):
    """PUT /basic-material 항목. id가 있으면 보낸 필드만 수정하고, 없으면 새로 추가한다(group이 없으면 기타)."""

    id = Int32Field(required=False)
    name = CsvSafeNameField(required=False)
    price = Int32Field(required=False)
    # 비우려면 null을 보낸다
    actualPrice = Int32Field(source="actual_price", required=False, allow_null=True, min_value=0)
    group = serializers.ChoiceField(choices=BasicMaterialGroup.choices, required=False)


class BasicMaterialIdsSerializer(serializers.Serializer):
    """DELETE /basic-material 본문. DELETE /product(ProductIdsSerializer)처럼 {"ids": [...]}와 [...]를 둘 다 받는다."""

    ids = serializers.ListField(child=Int32Field())

    def to_internal_value(self, data):
        if isinstance(data, list):
            data = {"ids": data}
        return super().to_internal_value(data)
