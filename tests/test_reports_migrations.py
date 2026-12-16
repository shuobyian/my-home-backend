"""reports 마이그레이션. 바꿀 값 대상 MARKET을 BASIC_MATERIAL로 옮기고 되돌리는지 본다."""

import pytest
from django.db import connection
from django.db.migrations.executor import MigrationExecutor

pytestmark = pytest.mark.django_db(transaction=True)

BEFORE = [("reports", "0001_initial")]
AFTER = [("reports", "0002_change_target_basic_material")]


def migrate(targets=None):
    executor = MigrationExecutor(connection)
    executor.migrate(targets or executor.loader.graph.leaf_nodes())
    return executor


def targets(executor, state):
    model = executor.loader.project_state(state).apps.get_model("reports", "ReportChange")
    return list(model.objects.order_by("id").values_list("target", flat=True))


def test_moves_market_target_to_basic_material_and_back():
    executor = migrate(BEFORE)
    try:
        apps = executor.loader.project_state(BEFORE).apps
        report = apps.get_model("reports", "Report").objects.create(kind="DATA", title="시세 제보")
        change = apps.get_model("reports", "ReportChange")
        for target in ["MARKET", "PRODUCT"]:
            change.objects.create(
                report=report, target=target, target_id=1, label="밀", field="price", before=1, after=2
            )

        executor = migrate(AFTER)
        moved = targets(executor, AFTER)
        executor = migrate(BEFORE)
        restored = targets(executor, BEFORE)
    finally:
        migrate()

    assert moved == ["BASIC_MATERIAL", "PRODUCT"]
    assert restored == ["MARKET", "PRODUCT"]
