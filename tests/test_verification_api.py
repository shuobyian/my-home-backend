"""닉네임 인증: 사진 제출, 관리자 승인·반려, 인증 전 회원의 회원 기능 제한."""

import base64

import pytest
from rest_framework.test import APIClient

from apps.accounts.models import NicknamePhoto, User
from apps.logs.models import Action, ActivityLog
from tests.factories import PHOTO, PHOTO_BYTES

pytestmark = pytest.mark.django_db

PASSWORD = "correct-horse-42"


def as_user(user):
    client = APIClient()
    client.force_authenticate(user=user)
    return client


def make_member(username="회원1", verification="NONE", **extra):
    return User.objects.create_user(
        username=username, password=PASSWORD, nickname="늘흰", verification=verification, **extra
    )


def make_admin():
    return User.objects.create_superuser("admin", password=PASSWORD)


def submit_photo(member, nickname=None):
    body = {"photo": PHOTO} if nickname is None else {"photo": PHOTO, "nickname": nickname}
    return as_user(member).patch("/auth/me", body, format="json")


def signup(**overrides):
    body = {"username": "회원1", "password": PASSWORD, "nickname": "늘흰", "photo": PHOTO} | overrides
    return APIClient().post("/auth/signup", body, format="json")


def data_url(content_type, data):
    return f"data:{content_type};base64,{base64.b64encode(data).decode()}"


# 가입할 때 사진을 함께 낸다


def test_signup_stores_photo_and_waits_for_review():
    response = signup()

    assert response.status_code == 201
    assert response.json()["user"]["verification"] == "PENDING"
    photo = NicknamePhoto.objects.get()
    assert photo.content_type == "image/png" and bytes(photo.data) == PHOTO_BYTES


def test_signup_requires_photo():
    response = APIClient().post(
        "/auth/signup", {"username": "회원1", "password": PASSWORD, "nickname": "늘흰"}, format="json"
    )

    assert response.status_code == 400
    assert response.json()["message"] == "photo: 닉네임이 보이는 인증 사진을 올려주세요."
    assert not User.objects.exists()


@pytest.mark.parametrize(
    "photo",
    [
        "",
        123,
        "not a data url",
        data_url("image/gif", b"GIF89a"),
        # 형식은 PNG라고 했지만 내용은 JPEG가 아니다
        data_url("image/png", b"\xff\xd8\xff" + b"0" * 8),
        "data:image/png;base64,!!!!",
        "data:image/png;base64,iVBORw0KGgo",  # 패딩이 맞지 않는 base64
    ],
)
def test_signup_rejects_non_image_photo(photo):
    response = signup(photo=photo)

    assert response.status_code == 400
    assert response.json()["message"] == "photo: JPG나 PNG 사진을 올려주세요."
    assert not User.objects.exists()


def test_signup_accepts_jpeg():
    assert signup(photo=data_url("image/jpeg", b"\xff\xd8\xff" + b"0" * 8)).status_code == 201


def test_signup_rejects_photo_over_2mb():
    response = signup(photo=data_url("image/png", PHOTO_BYTES + b"0" * (2 * 1024 * 1024)))

    assert response.status_code == 400
    assert response.json()["message"] == "photo: 사진은 2MB까지 올릴 수 있습니다."


# 인증 전 회원은 비로그인과 같이 회원 기능을 쓰지 못한다


@pytest.mark.parametrize("path", ["/inventory", "/report"])
@pytest.mark.parametrize("verification", ["NONE", "PENDING", "REJECTED"])
def test_unverified_member_cannot_use_member_api(path, verification):
    response = as_user(make_member(verification=verification)).get(path)

    assert response.status_code == 403
    assert response.json()["message"] == "닉네임 인증을 받은 회원만 쓸 수 있습니다."


@pytest.mark.parametrize("path", ["/inventory", "/report"])
def test_member_api_still_requires_login(path):
    assert APIClient().get(path).status_code == 401


@pytest.mark.parametrize("path", ["/inventory", "/report"])
def test_verified_member_and_admin_use_member_api(path):
    assert as_user(make_member(verification="APPROVED")).get(path).status_code == 200
    assert as_user(make_admin()).get(path).status_code == 200


def test_unverified_member_can_still_manage_own_account():
    member = make_member()
    client = as_user(member)

    assert client.get("/auth/me").json()["verification"] == "NONE"
    assert submit_photo(member).status_code == 200


# 회원이 사진을 다시 내거나 닉네임을 바꾼다


def test_submitting_photo_resets_rejection():
    member = make_member(verification="REJECTED", reject_reason="닉네임이 안 보입니다.")

    response = submit_photo(member)

    assert response.status_code == 200
    assert response.json() | {"id": None} == {
        "id": None,
        "username": "회원1",
        "nickname": "늘흰",
        "isAdmin": False,
        "verification": "PENDING",
        "rejectReason": "",
    }
    assert NicknamePhoto.objects.filter(user=member).exists()


def test_resubmitting_replaces_photo():
    member = make_member()
    submit_photo(member)
    jpeg = b"\xff\xd8\xff" + b"1" * 8

    as_user(member).patch("/auth/me", {"photo": data_url("image/jpeg", jpeg)}, format="json")

    photo = NicknamePhoto.objects.get(user=member)
    assert photo.content_type == "image/jpeg" and bytes(photo.data) == jpeg


def test_changing_nickname_needs_new_photo_and_new_review():
    member = make_member(verification="APPROVED")

    response = as_user(member).patch("/auth/me", {"nickname": "새벽"}, format="json")

    assert response.status_code == 400
    assert response.json()["message"] == "photo: 닉네임을 바꾸려면 새 닉네임이 보이는 인증 사진도 올려주세요."
    member.refresh_from_db()
    assert (member.nickname, member.verification) == ("늘흰", "APPROVED")

    assert submit_photo(member, nickname="새벽").json()["verification"] == "PENDING"
    assert as_user(member).get("/inventory").status_code == 403


def test_sending_same_nickname_without_photo_keeps_approval():
    member = make_member(verification="APPROVED")

    response = as_user(member).patch("/auth/me", {"nickname": "늘흰"}, format="json")

    assert response.status_code == 200
    assert response.json()["verification"] == "APPROVED"


def test_admin_changes_nickname_without_photo():
    admin = make_admin()

    response = as_user(admin).patch("/auth/me", {"nickname": "운영자"}, format="json")

    assert response.status_code == 200
    assert response.json()["verification"] == "APPROVED"


# 관리자가 대기 회원을 보고 승인·반려한다


def test_admin_lists_members_without_admins():
    make_admin()
    waiting = make_member("회원1")
    submit_photo(waiting)
    make_member("회원2", verification="APPROVED")

    response = as_user(User.objects.get(username="admin")).get("/auth/users", {"page": 0, "size": 10})

    assert response.status_code == 200
    body = response.json()
    assert body["totalElements"] == 2
    assert [m["username"] for m in body["content"]] == ["회원2", "회원1"]
    assert body["content"][0]["photoUploadedAt"] is None
    assert body["content"][1]["photoUploadedAt"] is not None
    assert set(body["content"][1]) == {"id", "username", "nickname", "verification", "rejectReason", "photoUploadedAt"}


def test_admin_filters_members_by_verification():
    admin = make_admin()
    make_member("회원1", verification="PENDING")
    make_member("회원2", verification="APPROVED")

    response = as_user(admin).get("/auth/users", {"verification": "PENDING"})

    assert [m["username"] for m in response.json()["content"]] == ["회원1"]
    assert as_user(admin).get("/auth/users", {"verification": "WRONG"}).status_code == 400


@pytest.mark.parametrize(
    "method, path",
    [("get", "/auth/users"), ("get", "/auth/users/1/photo"), ("patch", "/auth/users/1")],
)
def test_only_admin_reviews_members(method, path):
    member = make_member(verification="APPROVED")

    assert getattr(as_user(member), method)(path, {}, format="json").status_code == 403
    assert getattr(APIClient(), method)(path, {}, format="json").status_code == 401


def test_admin_sees_photo_as_data_url():
    admin = make_admin()
    member = make_member()
    submit_photo(member)

    response = as_user(admin).get(f"/auth/users/{member.id}/photo")

    assert response.status_code == 200
    assert response.json() == {"photo": PHOTO}


def test_photo_of_member_without_photo_is_not_found():
    admin = make_admin()
    member = make_member()

    response = as_user(admin).get(f"/auth/users/{member.id}/photo")

    assert response.status_code == 404
    assert response.json()["message"] == "심사할 인증 사진이 없습니다."


def test_approving_unlocks_member_api_and_removes_photo():
    admin = make_admin()
    member = make_member()
    submit_photo(member)

    response = as_user(admin).patch(
        f"/auth/users/{member.id}", {"verification": "APPROVED", "nickname": "늘흰"}, format="json"
    )

    assert response.status_code == 200
    assert response.json() | {"id": None} == {
        "id": None,
        "username": "회원1",
        "nickname": "늘흰",
        "verification": "APPROVED",
        "rejectReason": "",
        "photoUploadedAt": None,
    }
    assert not NicknamePhoto.objects.exists()
    member.refresh_from_db()
    assert as_user(member).get("/inventory").status_code == 200
    log = ActivityLog.objects.get(action=Action.NICKNAME_REVIEW)
    assert log.username == "admin"
    assert log.detail == {
        "userId": member.id,
        "username": "회원1",
        "nickname": "늘흰",
        "verification": "APPROVED",
        "rejectReason": "",
    }


def test_rejecting_keeps_reason_for_member():
    admin = make_admin()
    member = make_member()
    submit_photo(member)

    body = {"verification": "REJECTED", "nickname": "늘흰", "rejectReason": "닉네임이 안 보입니다."}
    response = as_user(admin).patch(f"/auth/users/{member.id}", body, format="json")

    assert response.status_code == 200
    assert not NicknamePhoto.objects.exists()
    member.refresh_from_db()
    me = as_user(member).get("/auth/me").json()
    assert (me["verification"], me["rejectReason"]) == ("REJECTED", "닉네임이 안 보입니다.")
    assert as_user(member).get("/report").status_code == 403


def test_approving_clears_reason_sent_by_mistake():
    admin = make_admin()
    member = make_member(verification="PENDING")

    body = {"verification": "APPROVED", "nickname": "늘흰", "rejectReason": "필요 없는 사유"}
    response = as_user(admin).patch(f"/auth/users/{member.id}", body, format="json")

    assert response.json()["rejectReason"] == ""


def test_review_fails_when_member_changed_nickname_meanwhile():
    admin = make_admin()
    member = make_member()
    submit_photo(member, nickname="새벽")

    response = as_user(admin).patch(
        f"/auth/users/{member.id}", {"verification": "APPROVED", "nickname": "늘흰"}, format="json"
    )

    assert response.status_code == 400
    assert response.json()["message"] == (
        "nickname: 그사이 회원이 닉네임을 바꿨습니다. 목록을 새로 불러와 다시 확인해주세요."
    )
    member.refresh_from_db()
    assert member.verification == "PENDING"


@pytest.mark.parametrize("verification", ["PENDING", "NONE", "", None])
def test_review_accepts_only_approve_or_reject(verification):
    admin = make_admin()
    member = make_member(verification="PENDING")

    response = as_user(admin).patch(
        f"/auth/users/{member.id}", {"verification": verification, "nickname": "늘흰"}, format="json"
    )

    assert response.status_code == 400
    assert response.json()["message"].startswith("verification:")


def test_admin_account_is_not_a_review_target():
    admin = make_admin()

    response = as_user(admin).patch(
        f"/auth/users/{admin.id}", {"verification": "REJECTED", "nickname": admin.nickname}, format="json"
    )

    assert response.status_code == 404
    assert as_user(admin).patch("/auth/users/999", {}, format="json").status_code == 404
