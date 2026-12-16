from django.db import migrations, models

# 바꿀 값 대상 MARKET(시세)의 새 이름 BASIC_MATERIAL(기초 재료). 저장된 값도 함께 옮긴다.
OLD, NEW = "MARKET", "BASIC_MATERIAL"


def forwards(apps, schema_editor):
    apps.get_model("reports", "ReportChange").objects.filter(target=OLD).update(target=NEW)


def backwards(apps, schema_editor):
    apps.get_model("reports", "ReportChange").objects.filter(target=NEW).update(target=OLD)


class Migration(migrations.Migration):
    dependencies = [("reports", "0001_initial")]

    operations = [
        migrations.AlterField(
            model_name="reportchange",
            name="target",
            field=models.CharField(
                choices=[
                    ("EXPERIENCE", "레벨 경험치"),
                    ("BASIC_MATERIAL", "기초 재료"),
                    ("PRODUCT", "물품"),
                    ("MATERIAL", "물품 재료"),
                ],
                max_length=20,
            ),
        ),
        migrations.RunPython(forwards, backwards),
    ]
