"""시세(market) 테이블을 기초 재료(basic_material)로 이름을 바꾼다. 데이터·id·제약은 그대로다.

앱 label은 markets로 두므로 마이그레이션 기록과 다른 앱의 의존성은 바뀌지 않는다.
테이블에 db_table이 정해져 있어 RenameModel은 상태만 바꾸고, 실제 테이블 이름은 AlterModelTable이 바꾼다.
시퀀스·인덱스 이름(market_...)은 그대로 남지만 동작에는 영향이 없다.
"""

from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ("markets", "0002_market_group"),
        # 예전 이름(markets.market)을 가리키는 마이그레이션이 모두 먼저 돌아야 한다.
        ("inventories", "0002_inventoryitem_market_fk"),
    ]

    operations = [
        migrations.RenameModel(old_name="Market", new_name="BasicMaterial"),
        migrations.AlterModelTable(name="basicmaterial", table="basic_material"),
    ]
