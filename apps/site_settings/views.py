from rest_framework.response import Response
from rest_framework.views import APIView

from apps.common.permissions import IsAdminOrReadOnly
from apps.site_settings import services
from apps.site_settings.serializers import SiteSettingSerializer


class SiteSettingView(APIView):
    """사이트 전체 설정(테마). 조회는 누구나, 변경은 관리자만 한다."""

    permission_classes = [IsAdminOrReadOnly]

    def get(self, request):
        return Response(SiteSettingSerializer(services.get_site_setting()).data)

    def put(self, request):
        serializer = SiteSettingSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(SiteSettingSerializer(services.update_site_setting(**serializer.validated_data)).data)
