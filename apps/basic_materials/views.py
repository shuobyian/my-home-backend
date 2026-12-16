from rest_framework.response import Response
from rest_framework.views import APIView

from apps.basic_materials import services
from apps.basic_materials.serializers import (
    BasicMaterialIdsSerializer,
    BasicMaterialSerializer,
    BasicMaterialUpdateSerializer,
)
from apps.common.permissions import IsAdminOrReadOnly


class BasicMaterialView(APIView):
    permission_classes = [IsAdminOrReadOnly]

    def get(self, request):
        return Response(BasicMaterialSerializer(services.list_basic_materials(), many=True).data)

    def put(self, request):
        serializer = BasicMaterialUpdateSerializer(data=request.data, many=True)
        serializer.is_valid(raise_exception=True)
        saved = services.update_basic_materials(serializer.validated_data)
        return Response(BasicMaterialSerializer(saved, many=True).data)

    def delete(self, request):
        serializer = BasicMaterialIdsSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        deleted = services.delete_basic_materials(serializer.validated_data["ids"])
        return Response({"deletedIds": deleted})
