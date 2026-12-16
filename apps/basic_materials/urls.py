from apps.basic_materials import views
from apps.common.routing import route

urlpatterns = [
    route("market", views.BasicMaterialView.as_view()),
]
