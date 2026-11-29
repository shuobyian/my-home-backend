"""회원과 로그인 토큰 모델."""

from django.contrib.auth.models import AbstractUser
from django.contrib.auth.models import UserManager as BaseUserManager
from django.db import models
from django.db.models.functions import Lower

# 관리자 계정의 닉네임. 관리자는 게임 캐릭터가 아니라서 닉네임 대신 이 이름으로 보인다.
ADMIN_NICKNAME = "관리자"


# 값과 이름은 프론트엔드(my-home-frontend src/types/enums.ts VerificationType, domain/labels.ts)의 목록과 같아야 한다.
class Verification(models.TextChoices):
    NONE = "NONE", "미제출"
    PENDING = "PENDING", "인증 대기"
    APPROVED = "APPROVED", "인증됨"
    REJECTED = "REJECTED", "반려"


class UserManager(BaseUserManager):
    def create_superuser(self, username, email=None, password=None, **extra_fields):
        # createsuperuser는 닉네임을 묻지 않으므로 관리자 닉네임을 넣는다. 관리자는 닉네임 인증이 필요 없다.
        extra_fields.setdefault("nickname", ADMIN_NICKNAME)
        extra_fields.setdefault("verification", Verification.APPROVED)
        return super().create_superuser(username, email, password, **extra_fields)


class User(AbstractUser):
    """회원. is_staff가 True인 관리자만 물품·시세를 수정할 수 있다.

    기본 User를 쓰다가 바꾸려면 마이그레이션이 어려워서 처음부터 커스텀 모델로 둔다.
    """

    # 게임(놀러와 마이홈) 안의 닉네임. 필수이고, 게임과 달리 다른 회원과 같아도 된다.
    nickname = models.CharField(max_length=20)
    # 닉네임 인증. 회원이 올린 인증 사진(NicknamePhoto)을 관리자가 보고 승인·반려한다.
    verification = models.CharField(max_length=10, choices=Verification.choices, default=Verification.NONE)
    # 반려 사유(회원에게 보인다). 사진을 다시 올리거나 승인하면 비운다.
    reject_reason = models.CharField(max_length=200, blank=True)

    objects = UserManager()

    class Meta(AbstractUser.Meta):
        constraints = [
            # 'Admin'과 'admin'처럼 대소문자만 다른 아이디는 같은 아이디로 본다.
            models.UniqueConstraint(Lower("username"), name="user_username_ci_unique"),
            models.CheckConstraint(condition=~models.Q(nickname=""), name="user_nickname_not_blank"),
        ]

    @property
    def is_verified(self):
        """회원 기능(보유 재료·제보)을 쓸 수 있는지. 관리자는 닉네임 인증 없이 쓴다."""
        return self.is_staff or self.verification == Verification.APPROVED


class NicknamePhoto(models.Model):
    """닉네임 인증 사진. 회원마다 하나이고 다시 올리면 바뀐다. 관리자가 승인·반려하면 지운다.

    Render 무료 인스턴스는 재시작할 때 디스크가 비워져서 파일 대신 DB(Neon)에 바이트로 둔다.
    로그인 확인(토큰 → 회원)마다 사진까지 읽지 않도록 User와 나눈다.
    ponytail: 심사 전 사진(장당 최대 2MB)만 DB에 남는다. 대기 사진이 쌓여 Neon 무료 용량(0.5GB)이
    모자라면 객체 저장소(S3·R2 등)로 옮긴다.
    """

    user = models.OneToOneField(User, on_delete=models.CASCADE, primary_key=True, related_name="nickname_photo")
    content_type = models.CharField(max_length=20)
    data = models.BinaryField()
    uploaded_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user_id} ({self.uploaded_at:%Y-%m-%d %H:%M})"


class AuthToken(models.Model):
    """로그인 토큰. 로그인(기기)마다 하나씩 만들고, 원문 대신 SHA-256 해시만 저장한다."""

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="auth_tokens")
    digest = models.CharField(max_length=64, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(db_index=True)

    def __str__(self):
        return f"{self.user_id} (~{self.expires_at:%Y-%m-%d %H:%M})"
