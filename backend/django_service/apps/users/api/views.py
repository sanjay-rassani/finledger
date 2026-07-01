"""Auth & identity endpoints (Req §8.6, §9, ADR 003)."""

from __future__ import annotations

from typing import Any, cast

from django.contrib.auth import authenticate
from django.contrib.auth import login as django_login
from django.contrib.auth import logout as django_logout
from django.contrib.sessions.models import Session
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.common.api.throttling import AuthRateThrottle, MFARateThrottle
from apps.common.exceptions import DomainValidationError
from apps.users import services
from apps.users.api.serializers import (
    LoginSerializer,
    MFACodeSerializer,
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
    ProfileUpdateSerializer,
    RegisterSerializer,
    TokenRefreshSerializer,
    UserSerializer,
)
from apps.users.jwt import decode_token, issue_tokens
from apps.users.models import User


@method_decorator(ensure_csrf_cookie, name="get")
class CSRFView(APIView):
    """Issues the CSRF cookie for the SPA before unsafe requests."""

    permission_classes = [AllowAny]

    def get(self, request: Request) -> Response:
        return Response({"detail": "CSRF cookie set."})


class RegisterView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [AuthRateThrottle]

    def post(self, request: Request) -> Response:
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = services.register_user(**serializer.validated_data)
        # MVP: activate immediately (real email-verification delivery is Phase 2).
        services.activate_user(user)
        return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)


def _authenticate(request: Request, data: dict[str, Any]) -> User:
    user = authenticate(request, username=data["email"], password=data["password"])
    if user is None:
        raise DomainValidationError("Invalid credentials.", status=401)
    typed_user = user
    if typed_user.status in {User.Status.SUSPENDED, User.Status.DELETED}:
        raise DomainValidationError(f"Account is {typed_user.status}.", status=403)
    if typed_user.mfa_enabled:
        code = data.get("mfa_code") or ""
        if not services.verify_mfa_code(typed_user, code):
            raise DomainValidationError("MFA code required or invalid.", status=401)
    return typed_user


class LoginView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [AuthRateThrottle]

    def post(self, request: Request) -> Response:
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = _authenticate(request, serializer.validated_data)
        django_login(request, user)
        return Response(UserSerializer(user).data)


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request: Request) -> Response:
        django_logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)


class TokenObtainView(APIView):
    """JWT obtain for mobile/third-party clients (ADR 003)."""

    permission_classes = [AllowAny]
    throttle_classes = [AuthRateThrottle]

    def post(self, request: Request) -> Response:
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = _authenticate(request, serializer.validated_data)
        return Response(issue_tokens(str(user.id)))


class TokenRefreshView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [AuthRateThrottle]

    def post(self, request: Request) -> Response:
        serializer = TokenRefreshSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = decode_token(serializer.validated_data["refresh"], "refresh")
        if not User.objects.filter(pk=data["sub"]).exists():
            raise DomainValidationError("Unknown subject.", status=401)
        return Response(issue_tokens(data["sub"]))  # rotation: new pair


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request: Request) -> Response:
        return Response(UserSerializer(request.user).data)

    def patch(self, request: Request) -> Response:
        serializer = ProfileUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        user = services.update_profile(
            cast(User, request.user), **serializer.validated_data
        )
        return Response(UserSerializer(user).data)


class SessionListView(APIView):
    """List / revoke the current user's active sessions (Req §9)."""

    permission_classes = [IsAuthenticated]

    def get(self, request: Request) -> Response:
        now = timezone.now()
        current_key = request.session.session_key
        sessions = []
        for session in Session.objects.filter(expire_date__gte=now):
            data = session.get_decoded()
            if data.get("_auth_user_id") == str(request.user.id):
                sessions.append(
                    {
                        "session_key": session.session_key,
                        "expire_date": session.expire_date.isoformat(),
                        "current": session.session_key == current_key,
                    }
                )
        return Response({"sessions": sessions})

    def delete(self, request: Request) -> Response:
        key = request.query_params.get("session_key")
        if not key:
            raise DomainValidationError("session_key is required.", status=400)
        session = Session.objects.filter(session_key=key).first()
        if session and session.get_decoded().get("_auth_user_id") == str(
            request.user.id
        ):
            session.delete()
            return Response(status=status.HTTP_204_NO_CONTENT)
        return Response(status=status.HTTP_404_NOT_FOUND)


class MFAEnableView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [MFARateThrottle]

    def post(self, request: Request) -> Response:
        uri = services.begin_mfa_enrollment(cast(User, request.user))
        return Response({"provisioning_uri": uri})


class MFAConfirmView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [MFARateThrottle]

    def post(self, request: Request) -> Response:
        serializer = MFACodeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = services.confirm_mfa(
            cast(User, request.user), serializer.validated_data["code"]
        )
        return Response(UserSerializer(user).data)


class MFADisableView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [MFARateThrottle]

    def post(self, request: Request) -> Response:
        serializer = MFACodeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = services.disable_mfa(
            cast(User, request.user), serializer.validated_data["code"]
        )
        return Response(UserSerializer(user).data)


class PasswordResetRequestView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [AuthRateThrottle]

    def post(self, request: Request) -> Response:
        serializer = PasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        token = services.request_password_reset(serializer.validated_data["email"])
        body: dict[str, Any] = {
            "detail": "If the email exists, a reset link has been sent."
        }
        # In DEBUG, surface the token so the dev/demo flow can complete.
        from django.conf import settings

        if settings.DEBUG and token:
            body["debug_token"] = token
        return Response(body)


class PasswordResetConfirmView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [AuthRateThrottle]

    def post(self, request: Request) -> Response:
        serializer = PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        services.confirm_password_reset(
            serializer.validated_data["token"],
            serializer.validated_data["new_password"],
        )
        return Response({"detail": "Password updated."})
