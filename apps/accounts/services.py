from django.db import IntegrityError, transaction
from django.db.models import F
from django.utils import timezone

from apps.accounts.models import NicknamePhoto, User, Verification
from apps.accounts.tokens import issue_token
from apps.common.exceptions import BadRequest


@transaction.atomic
def signup(username, password, nickname, photo):
    """가입하고 로그인한다. 인증 사진을 함께 받아 관리자 심사(인증 대기)로 넘긴다."""
    try:
        with transaction.atomic():
            user = User.objects.create_user(
                username=username, password=password, nickname=nickname, verification=Verification.PENDING
            )
    except IntegrityError:
        raise BadRequest("이미 사용 중인 아이디입니다.") from None
    NicknamePhoto.objects.create(user=user, **photo)
    return issue_token(user)


@transaction.atomic
def update_profile(user, nickname=None, photo=None):
    """닉네임과 인증 사진을 바꾼다. 사진을 새로 올리면 다시 인증 대기가 된다."""
    if nickname is not None:
        user.nickname = nickname
    if photo is not None:
        NicknamePhoto.objects.update_or_create(user=user, defaults=photo)
        user.verification = Verification.PENDING
        user.reject_reason = ""
    user.save(update_fields=["nickname", "verification", "reject_reason"])


def list_members(verification=None):
    """관리자를 뺀 회원(최근 가입부터). 사진 자체는 읽지 않고 올린 시각만 붙인다."""
    members = (
        User.objects.filter(is_staff=False).annotate(photo_uploaded_at=F("nickname_photo__uploaded_at")).order_by("-id")
    )
    return members.filter(verification=verification) if verification else members


@transaction.atomic
def review(member, verification, reject_reason=""):
    """관리자가 닉네임 인증을 승인·반려한다. 심사가 끝난 사진은 지운다(DB 용량·개인정보).

    다시 인증받으려면(반려, 닉네임 변경) 회원이 사진을 새로 올린다.
    """
    member.verification = verification
    member.reject_reason = reject_reason if verification == Verification.REJECTED else ""
    member.save(update_fields=["verification", "reject_reason"])
    NicknamePhoto.objects.filter(user=member).delete()
    member.photo_uploaded_at = None


@transaction.atomic
def change_password(user, password):
    """비밀번호를 바꾸고 모든 기기의 로그인을 끊은 뒤, 지금 기기에서 쓸 토큰을 새로 준다."""
    user.set_password(password)
    user.save(update_fields=["password"])
    # 만료 토큰은 issue_token이 한꺼번에 지운다. 여기서 같이 지우면 동시에 발급하는 요청과 서로 행을 잠가 교착된다.
    user.auth_tokens.filter(expires_at__gt=timezone.now()).delete()
    return issue_token(user)
