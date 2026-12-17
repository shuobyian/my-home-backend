from apps.common.routing import route
from apps.site_settings import views

urlpatterns = [
    route("site-setting", views.SiteSettingView.as_view()),
]
