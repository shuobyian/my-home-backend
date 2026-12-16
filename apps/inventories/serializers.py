from rest_framework import serializers

from apps.common.fields import Int32Field
from apps.inventories.models import InventoryItem


class InventoryItemSerializer(serializers.ModelSerializer):
    basicMaterialId = serializers.IntegerField(source="basic_material_id")
    name = serializers.CharField(source="basic_material.name")

    class Meta:
        model = InventoryItem
        fields = ["basicMaterialId", "name", "count"]


class InventoryUpdateSerializer(serializers.Serializer):
    """PUT /inventory 항목. count를 0으로 보내면 보유 목록에서 뺀다."""

    basicMaterialId = Int32Field(source="basic_material_id")
    count = Int32Field(min_value=0)
