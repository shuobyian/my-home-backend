from apps.site_settings.models import SiteSetting


def get_site_setting():
    """저장한 설정. 아직 저장한 적이 없으면 기본값을 담은(DB에 없는) 설정을 돌려준다."""
    return SiteSetting.objects.filter(pk=SiteSetting.SINGLETON_ID).first() or SiteSetting()


def update_site_setting(**values):
    setting, _ = SiteSetting.objects.update_or_create(pk=SiteSetting.SINGLETON_ID, defaults=values)
    return setting
