"""markets(기초 재료) 마이그레이션. 시세를 이름으로 분류하고, 테이블 이름을 basic_material로 바꾸는지 본다."""

import pytest
from django.contrib.auth import get_user_model
from django.db import connection
from django.db.migrations.executor import MigrationExecutor

pytestmark = pytest.mark.django_db(transaction=True)

BEFORE_GROUP = [("markets", "0001_initial")]
AFTER_GROUP = [("markets", "0002_market_group")]


def migrate(targets=None):
    """targets 상태로 옮긴다. 없으면 최신 스키마로 옮긴다."""
    executor = MigrationExecutor(connection)
    executor.migrate(targets or executor.loader.graph.leaf_nodes())
    return executor


def market_model(executor, targets):
    """targets 시점의 시세(Market) 모델."""
    return executor.loader.project_state(targets).apps.get_model("markets", "Market")


def test_fills_group_by_name_and_leaves_unknown_as_etc():
    executor = migrate(BEFORE_GROUP)
    try:
        old_market = market_model(executor, BEFORE_GROUP)
        old_market.objects.bulk_create(old_market(name=name, price=1) for name in ["밀", "철", "이스터 에그", "금화"])
        executor = migrate(AFTER_GROUP)
        groups = dict(market_model(executor, AFTER_GROUP).objects.values_list("name", "group"))
    finally:
        # 다음 테스트를 위해 최신 스키마로 되돌린다.
        migrate()

    assert groups == {"밀": "CROP", "철": "MINERAL", "이스터 에그": "EVENT", "금화": "ETC"}


BEFORE_RENAME = [("markets", "0002_market_group"), ("inventories", "0002_inventoryitem_market_fk")]
AFTER_RENAME = [("markets", "0003_rename_market_basic_material"), ("inventories", "0003_rename_market_basic_material")]


def test_renames_market_to_basic_material_keeping_rows_and_inventory():
    executor = migrate(BEFORE_RENAME)
    try:
        state = executor.loader.project_state(BEFORE_RENAME).apps
        old_market = state.get_model("markets", "Market")
        wheat = old_market.objects.create(name="밀", price=5, group="CROP")
        # 회원 테이블은 이 테스트에서 되돌리지 않아 최신 스키마다
        user = get_user_model().objects.create(username="회원", nickname="회원")
        state.get_model("inventories", "InventoryItem").objects.create(user_id=user.pk, market_id=wheat.pk, count=3)

        executor = migrate(AFTER_RENAME)
        state = executor.loader.project_state(AFTER_RENAME).apps
        materials = list(
            state.get_model("markets", "BasicMaterial").objects.values_list("id", "name", "price", "group")
        )
        items = list(state.get_model("inventories", "InventoryItem").objects.values_list("basic_material_id", "count"))
        tables = connection.introspection.table_names()
    finally:
        migrate()

    assert materials == [(wheat.pk, "밀", 5, "CROP")]
    assert items == [(wheat.pk, 3)]
    assert "basic_material" in tables and "market" not in tables


BEFORE_ACTUAL = [("markets", "0003_rename_market_basic_material")]
AFTER_ACTUAL = [("markets", "0004_basic_material_actual_price")]


def test_fills_actual_price_by_name_and_leaves_unknown_empty():
    executor = migrate(BEFORE_ACTUAL)
    try:
        old = executor.loader.project_state(BEFORE_ACTUAL).apps.get_model("markets", "BasicMaterial")
        old.objects.bulk_create(old(name=name, price=1) for name in ["밀", "빨간 별 열매", "자수정"])
        executor = migrate(AFTER_ACTUAL)
        new = executor.loader.project_state(AFTER_ACTUAL).apps.get_model("markets", "BasicMaterial")
        prices = dict(new.objects.values_list("name", "actual_price"))
    finally:
        migrate()

    assert prices == {"밀": 1000, "빨간 별 열매": 3000, "자수정": None}
