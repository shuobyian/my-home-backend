from rest_framework.permissions import SAFE_METHODS, BasePermission, IsAuthenticated


class IsAdminOrReadOnly(BasePermission):
    """조회(GET)는 누구나, 쓰기는 관리자(is_staff)만 할 수 있다."""

    def has_permission(self, request, view):
        return request.method in SAFE_METHODS or bool(request.user and request.user.is_staff)


class IsVerifiedMember(IsAuthenticated):
    """닉네임 인증을 받은 회원(관리자 포함)만 쓴다. 로그인하지 않았으면 401, 인증 전이면 403이다."""

    message = "닉네임 인증을 받은 회원만 쓸 수 있습니다."

    def has_permission(self, request, view):
        return super().has_permission(request, view) and request.user.is_verified
