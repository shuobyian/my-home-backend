from django.apps import AppConfig


class BasicMaterialsConfig(AppConfig):
    name = "apps.basic_materials"
    # 예전 앱 이름(markets)을 label로 그대로 둔다. label을 바꾸면 django_migrations 기록과
    # 다른 앱 마이그레이션의 의존성(("markets", ...))을 모두 고쳐야 하는데 겉으로 바뀌는 것이 없다.
    label = "markets"
