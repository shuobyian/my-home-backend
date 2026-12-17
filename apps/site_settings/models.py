"""모든 방문자에게 똑같이 적용되는 사이트 설정."""

from django.db import models


# 값은 프론트엔드(my-home-frontend src/types/enums.ts SiteTheme)의 목록과 같아야 한다.
class Theme(models.TextChoices):
    MYHOME = "MYHOME", "놀러와 마이홈"
    MAPLESTORY = "MAPLESTORY", "메이플스토리"


class SiteSetting(models.Model):
    """사이트 전체 설정. 한 줄(id=1)만 둔다. 관리자가 한 번도 바꾸지 않았으면 줄이 없고 기본값을 쓴다."""

    SINGLETON_ID = 1

    id = models.PositiveSmallIntegerField(primary_key=True, default=SINGLETON_ID, editable=False)
    theme = models.CharField(max_length=20, choices=Theme.choices, default=Theme.MYHOME)

    class Meta:
        db_table = "site_setting"
        constraints = [
            models.CheckConstraint(condition=models.Q(id=1), name="site_setting_singleton"),
        ]

    def __str__(self):
        return f"theme={self.theme}"
