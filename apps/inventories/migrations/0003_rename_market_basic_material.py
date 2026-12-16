"""보유 재료의 시세 외래 키(market)를 기초 재료(basic_material)로 이름을 바꾼다.

컬럼은 market_id → basic_material_id로 이름만 바뀌고 값과 외래 키는 그대로다.
유니크 제약은 이름에 필드명이 들어 있어 지우고 같은 내용으로 다시 만든다(이미 유일한 값이라 실패하지 않는다).
"""

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("inventories", "0002_inventoryitem_market_fk"),
        ("markets", "0003_rename_market_basic_material"),
    ]

    operations = [
        migrations.RemoveConstraint(model_name="inventoryitem", name="inventory_item_user_market_unique"),
        migrations.RenameField(model_name="inventoryitem", old_name="market", new_name="basic_material"),
        # 상태의 참조 대상을 새 모델 이름(markets.basicmaterial)으로 맞춘다. 가리키는 테이블은 같다.
        migrations.AlterField(
            model_name="inventoryitem",
            name="basic_material",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE, related_name="+", to="markets.basicmaterial"
            ),
        ),
        migrations.AddConstraint(
            model_name="inventoryitem",
            constraint=models.UniqueConstraint(
                fields=("user", "basic_material"), name="inventory_item_user_basic_material_unique"
            ),
        ),
    ]
