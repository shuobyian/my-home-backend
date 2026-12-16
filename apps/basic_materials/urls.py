from apps.basic_materials import views
from apps.common.routing import route

urlpatterns = [
    route("basic-material", views.BasicMaterialView.as_view()),
]
