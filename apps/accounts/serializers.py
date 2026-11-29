import base64
import binascii
import re

from django.contrib.auth import authenticate, password_validation
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from apps.accounts.models import User, Verification

# 닉네임 인증 사진. 프론트는 사진을 줄여 JPEG data URL로 보낸다.
PHOTO_MAX_BYTES = 2 * 1024 * 1024
PHOTO_DATA_URL = re.compile(r"data:(image/jpeg|image/png);base64,([A-Za-z0-9+/]+=*)")
# 선언한 형식과 실제 내용이 같은지 앞 바이트(파일 시그니처)로 확인한다.
PHOTO_SIGNATURES = {"image/jpeg": b"\xff\xd8\xff", "image/png": b"\x89PNG\r\n\x1a\n"}


class PasswordField(serializers.CharField):
    """비밀번호 입력. 앞뒤 공백도 비밀번호로 받는다."""

    def __init__(self, **kwargs):
        super().__init__(trim_whitespace=False, max_length=128, **kwargs)


def check_password_strength(password, user):
    """settings.AUTH_PASSWORD_VALIDATORS(길이, 흔한 비밀번호, 숫자만, 아이디와 비슷함)로 검사한다."""
    try:
        password_validation.validate_password(password, user)
    except DjangoValidationError as error:
        raise serializers.ValidationError(error.messages) from None


def check_current_password(user, password):
    if not user.check_password(password):
        raise serializers.ValidationError("비밀번호가 올바르지 않습니다.")
    return password


class UsernameField(serializers.CharField):
    """아이디 입력. 저장할 때(create_user)처럼 NFKC로 바꾼 뒤 검사하고 찾는다 (예: 전각 'ａ' → 'a')."""

    def to_internal_value(self, data):
        return User.normalize_username(super().to_internal_value(data))


class PhotoField(serializers.Field):
    """닉네임 인증 사진. "data:image/jpeg;base64,..." 문자열을 {content_type, data}로 바꾼다."""

    default_error_messages = {
        "required": "닉네임이 보이는 인증 사진을 올려주세요.",
        "invalid": "JPG나 PNG 사진을 올려주세요.",
        "too_large": "사진은 2MB까지 올릴 수 있습니다.",
    }

    def to_internal_value(self, value):
        if not isinstance(value, str):
            self.fail("invalid")
        # 정규식으로 읽기 전에 길이부터 본다 (base64는 원본의 4/3배).
        if len(value) > PHOTO_MAX_BYTES * 4 // 3 + 100:
            self.fail("too_large")
        match = PHOTO_DATA_URL.fullmatch(value)
        if match is None:
            self.fail("invalid")
        content_type, encoded = match.groups()
        try:
            data = base64.b64decode(encoded, validate=True)
        except binascii.Error:
            self.fail("invalid")
        if len(data) > PHOTO_MAX_BYTES:
            self.fail("too_large")
        if not data.startswith(PHOTO_SIGNATURES[content_type]):
            self.fail("invalid")
        return {"content_type": content_type, "data": data}


def photo_data_url(photo):
    """저장한 인증 사진(NicknamePhoto)을 <img src>에 바로 쓸 수 있는 data URL로 바꾼다."""
    return f"data:{photo.content_type};base64,{base64.b64encode(bytes(photo.data)).decode()}"


class SignupSerializer(serializers.Serializer):
    username = UsernameField(max_length=150, validators=[User.username_validator])
    password = PasswordField()
    # 앞뒤 공백은 빼고 저장한다. 공백뿐이면 빈 값으로 본다.
    nickname = serializers.CharField(max_length=20)
    photo = PhotoField()

    def validate(self, attrs):
        try:
            check_password_strength(attrs["password"], User(username=attrs["username"]))
        except serializers.ValidationError as error:
            raise serializers.ValidationError({"password": error.detail}) from None
        return attrs


class LoginSerializer(serializers.Serializer):
    username = UsernameField(max_length=150)
    password = PasswordField()

    def validate(self, attrs):
        user = authenticate(username=attrs["username"], password=attrs["password"])
        if user is None:
            # 없는 아이디인지 비밀번호가 틀렸는지 알려 주지 않는다.
            raise serializers.ValidationError("아이디 또는 비밀번호가 올바르지 않습니다.")
        return {"user": user}


class PasswordChangeSerializer(serializers.Serializer):
    """PUT /auth/password. context["user"]는 로그인한 회원."""

    currentPassword = PasswordField(source="current_password")
    newPassword = PasswordField(source="new_password")

    def validate_currentPassword(self, value):
        return check_current_password(self.context["user"], value)

    def validate_newPassword(self, value):
        check_password_strength(value, self.context["user"])
        return value


class WithdrawSerializer(serializers.Serializer):
    """DELETE /auth/me (탈퇴). context["user"]는 로그인한 회원."""

    password = PasswordField()

    def validate_password(self, value):
        return check_current_password(self.context["user"], value)


class ProfileSerializer(serializers.ModelSerializer):
    """PATCH /auth/me. 닉네임과 인증 사진을 바꾼다(아이디는 바꿀 수 없다). 닉네임 앞뒤 공백은 빼고 저장한다.

    회원이 닉네임을 바꾸면 새 닉네임이 보이는 사진도 함께 받는다. 관리자는 닉네임 인증이 필요 없다.
    """

    photo = PhotoField(required=False)

    class Meta:
        model = User
        fields = ["nickname", "photo"]

    def validate(self, attrs):
        user = self.instance
        renamed = attrs.get("nickname", user.nickname) != user.nickname
        if renamed and "photo" not in attrs and not user.is_staff:
            raise serializers.ValidationError({"photo": "닉네임을 바꾸려면 새 닉네임이 보이는 인증 사진도 올려주세요."})
        return attrs


class UserSerializer(serializers.ModelSerializer):
    isAdmin = serializers.BooleanField(source="is_staff", read_only=True)
    rejectReason = serializers.CharField(source="reject_reason", read_only=True)

    class Meta:
        model = User
        fields = ["id", "username", "nickname", "isAdmin", "verification", "rejectReason"]


class MemberSerializer(serializers.ModelSerializer):
    """관리자가 보는 회원 목록 한 줄. photoUploadedAt이 null이면 심사할 사진이 없다."""

    rejectReason = serializers.CharField(source="reject_reason", read_only=True)
    photoUploadedAt = serializers.DateTimeField(source="photo_uploaded_at", read_only=True)

    class Meta:
        model = User
        fields = ["id", "username", "nickname", "verification", "rejectReason", "photoUploadedAt"]


class ReviewSerializer(serializers.Serializer):
    """PATCH /auth/users/<id> (관리자). context["member"]는 심사할 회원.

    관리자가 사진과 함께 본 닉네임(nickname)을 보내서, 그사이 회원이 닉네임을 바꿨으면 승인하지 않는다.
    """

    verification = serializers.ChoiceField([Verification.APPROVED, Verification.REJECTED])
    nickname = serializers.CharField(max_length=20, trim_whitespace=False)
    rejectReason = serializers.CharField(source="reject_reason", max_length=200, required=False, allow_blank=True)

    def validate_nickname(self, value):
        if value != self.context["member"].nickname:
            raise serializers.ValidationError(
                "그사이 회원이 닉네임을 바꿨습니다. 목록을 새로 불러와 다시 확인해주세요."
            )
        return value


class SessionSerializer(serializers.Serializer):
    """로그인 응답. token은 이후 요청의 Authorization: Bearer 헤더에 넣는다."""

    token = serializers.CharField()
    expiresAt = serializers.DateTimeField(source="expires_at")
    user = UserSerializer()
