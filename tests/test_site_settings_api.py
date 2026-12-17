import pytest
from django.db import IntegrityError, transaction
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.site_settings.models import SiteSetting

pytestmark = pytest.mark.django_db


def test_default_theme_without_saved_setting(anon_client):
    response = anon_client.get("/site-setting")

    assert response.status_code == 200
    assert response.json() == {"theme": "MYHOME"}
    # 조회만으로 줄을 만들지 않는다.
    assert not SiteSetting.objects.exists()


def test_admin_changes_theme_for_everyone(client, anon_client):
    for theme in ["MAPLESTORY", "MYHOME", "MAPLESTORY"]:
        response = client.put("/site-setting", {"theme": theme}, format="json")

        assert response.status_code == 200
        assert response.json() == {"theme": theme}
        assert anon_client.get("/site-setting").json() == {"theme": theme}
    assert SiteSetting.objects.count() == 1


def test_only_admin_can_change_theme(anon_client):
    member = APIClient()
    member.force_authenticate(
        user=User.objects.create_user(
            username="회원1", password="correct-horse-42", nickname="늘흰", verification="APPROVED"
        )
    )

    assert anon_client.put("/site-setting", {"theme": "MAPLESTORY"}, format="json").status_code == 401
    assert member.put("/site-setting", {"theme": "MAPLESTORY"}, format="json").status_code == 403
    assert anon_client.get("/site-setting").json() == {"theme": "MYHOME"}


@pytest.mark.parametrize("body", [{}, {"theme": None}, {"theme": ""}, {"theme": "maplestory"}, {"theme": "DARK"}, []])
def test_invalid_theme_is_rejected(client, body):
    client.put("/site-setting", {"theme": "MAPLESTORY"}, format="json")

    response = client.put("/site-setting", body, format="json")

    assert response.status_code == 400
    assert client.get("/site-setting").json() == {"theme": "MAPLESTORY"}


def test_second_row_is_rejected():
    with pytest.raises(IntegrityError), transaction.atomic():
        SiteSetting.objects.create(id=2)
