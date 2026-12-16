from rest_framework import serializers

from apps.common.fields import Int32Field, accept_old_key
from apps.inventories.models import InventoryItem


class InventoryItemSerializer(serializers.ModelSerializer):
    basicMaterialId = serializers.IntegerField(source="basic_material_id")
    # 옛 이름. 프론트엔드가 basicMaterialId로 옮긴 뒤 지운다.
    marketId = serializers.IntegerField(source="basic_material_id")
    name = serializers.CharField(source="basic_material.name")

    class Meta:
        model = InventoryItem
        fields = ["basicMaterialId", "marketId", "name", "count"]


class InventoryUpdateSerializer(serializers.Serializer):
    """PUT /inventory 항목. count를 0으로 보내면 보유 목록에서 뺀다. 옛 이름 marketId도 받는다."""

    basicMaterialId = Int32Field(source="basic_material_id")
    count = Int32Field(min_value=0)

    def to_internal_value(self, data):
        return super().to_internal_value(accept_old_key(data, "marketId", "basicMaterialId"))
