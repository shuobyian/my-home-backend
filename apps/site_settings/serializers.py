from rest_framework import serializers

from apps.site_settings.models import SiteSetting, Theme


class SiteSettingSerializer(serializers.ModelSerializer):
    # 모델에 기본값이 있어 ModelSerializer는 생략을 허용한다. 빈 본문으로 기본 테마가 되지 않도록 필수로 받는다.
    theme = serializers.ChoiceField(choices=Theme.choices)

    class Meta:
        model = SiteSetting
        fields = ["theme"]
