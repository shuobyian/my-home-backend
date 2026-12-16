from apps.basic_materials import views
from apps.common.routing import route

urlpatterns = [
    route("basic-material", views.BasicMaterialView.as_view()),
    # 옛 주소. 프론트엔드가 /basic-material로 옮긴 뒤 지운다.
    route("market", views.BasicMaterialView.as_view()),
]
