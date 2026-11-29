from rest_framework import status
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.permissions import IsAdminUser, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts import services
from apps.accounts.models import NicknamePhoto, Verification
from apps.accounts.serializers import (
    LoginSerializer,
    MemberSerializer,
    PasswordChangeSerializer,
    ProfileSerializer,
    ReviewSerializer,
    SessionSerializer,
    SignupSerializer,
    UserSerializer,
    WithdrawSerializer,
    photo_data_url,
)
from apps.accounts.tokens import issue_token
from apps.common.params import paginate, query_choice, query_page
from apps.logs.models import Action
from apps.logs.services import record


class SignupView(APIView):
    # 토큰을 붙이면 쓰로틀이 IP 대신 회원별로 세어 우회되므로, 가입·로그인은 토큰을 읽지 않는다.
    authentication_classes = []
    throttle_scope = "signup"

    def post(self, request):
        serializer = SignupSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        session = services.signup(**serializer.validated_data)
        record(request, Action.SIGNUP, user=session["user"])
        return Response(SessionSerializer(session).data, status=status.HTTP_201_CREATED)


class LoginView(APIView):
    authentication_classes = []
    throttle_scope = "auth"

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        if not serializer.is_valid():
            # 남의 아이디로 비밀번호를 맞춰 보는 시도를 찾을 수 있게 입력한 아이디를 남긴다.
            username = request.data.get("username") if isinstance(request.data, dict) else None
            record(request, Action.LOGIN_FAILED, username=username if isinstance(username, str) else "")
            raise ValidationError(serializer.errors)
        session = issue_token(serializer.validated_data["user"])
        record(request, Action.LOGIN, user=session["user"])
        return Response(SessionSerializer(session).data)


class LogoutView(APIView):
    def post(self, request):
        # 이 기기의 토큰만 지운다. 토큰이 없거나 이미 만료됐어도 성공으로 본다.
        if request.auth is not None:
            request.auth.delete()
            record(request, Action.LOGOUT)
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_scope = "auth"

    def get_throttles(self):
        # 비밀번호를 확인하는 탈퇴만 횟수를 제한한다.
        return super().get_throttles() if self.request.method == "DELETE" else []

    def get(self, request):
        return Response(UserSerializer(request.user).data)

    def patch(self, request):
        user = request.user
        serializer = ProfileSerializer(user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        before = user.nickname
        services.update_profile(user, **serializer.validated_data)
        if user.nickname != before:
            record(request, Action.PROFILE_UPDATE, detail={"before": before, "after": user.nickname})
        if "photo" in serializer.validated_data:
            record(request, Action.NICKNAME_PHOTO, detail={"nickname": user.nickname})
        return Response(UserSerializer(user).data)

    def delete(self, request):
        serializer = WithdrawSerializer(data=request.data, context={"user": request.user})
        serializer.is_valid(raise_exception=True)
        # 로그는 회원이 지워져도 아이디와 함께 남는다 (user만 null).
        record(request, Action.WITHDRAW)
        # 토큰도 함께 지워진다 (CASCADE).
        request.user.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class PasswordView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_scope = "auth"

    def put(self, request):
        serializer = PasswordChangeSerializer(data=request.data, context={"user": request.user})
        serializer.is_valid(raise_exception=True)
        session = services.change_password(request.user, serializer.validated_data["new_password"])
        record(request, Action.PASSWORD_CHANGE)
        return Response(SessionSerializer(session).data)


class MemberListView(APIView):
    """회원(관리자 제외)과 닉네임 인증 상태 목록. 관리자만 본다."""

    permission_classes = [IsAdminUser]

    def get(self, request):
        page, size = query_page(request)
        members = services.list_members(query_choice(request, "verification", Verification))
        items, total = paginate(members, page, size)
        return Response({"totalElements": total, "content": MemberSerializer(items, many=True).data})


def get_member(pk):
    member = services.list_members().filter(pk=pk).first()
    if member is None:
        raise NotFound("존재하지 않는 회원입니다.")
    return member


class MemberDetailView(APIView):
    """관리자가 닉네임 인증을 승인·반려한다."""

    permission_classes = [IsAdminUser]

    def patch(self, request, pk):
        member = get_member(pk)
        serializer = ReviewSerializer(data=request.data, context={"member": member})
        serializer.is_valid(raise_exception=True)
        verification = serializer.validated_data["verification"]
        reject_reason = serializer.validated_data.get("reject_reason", "")
        services.review(member, verification, reject_reason)
        record(
            request,
            Action.NICKNAME_REVIEW,
            detail={
                "userId": member.id,
                "username": member.username,
                "nickname": member.nickname,
                "verification": member.verification,
                "rejectReason": member.reject_reason,
            },
        )
        return Response(MemberSerializer(member).data)


class MemberPhotoView(APIView):
    """심사할 인증 사진 {photo: data URL}. 사진이 없으면(심사가 끝났거나 올리지 않음) 404."""

    permission_classes = [IsAdminUser]

    def get(self, request, pk):
        photo = NicknamePhoto.objects.filter(user__is_staff=False, pk=pk).first()
        if photo is None:
            raise NotFound("심사할 인증 사진이 없습니다.")
        return Response({"photo": photo_data_url(photo)})
