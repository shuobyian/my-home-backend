"""비밀번호 검사기."""

from django.contrib.auth import password_validation


class UsernameSimilarityValidator(password_validation.UserAttributeSimilarityValidator):
    """비밀번호가 아이디와 너무 비슷하면 거절한다.

    Django 한국어 번역은 "%(verbose_name)s와"로 조사를 고정해서 "사용자 이름와"가 된다.
    가입에서 받는 값은 아이디뿐이라(이름·이메일은 비어 있다) 아이디만 보고 문구를 직접 쓴다.
    """

    def __init__(self):
        super().__init__(user_attributes=("username",))

    def get_error_message(self):
        return "비밀번호가 아이디와 너무 유사합니다."
