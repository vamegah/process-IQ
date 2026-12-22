import secrets

from django.conf import settings
from django.contrib.auth.hashers import check_password, make_password
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from apps.audit_logs.services import record_event
from config.common.exceptions import error_body

from .models import User
from .serializers import AccessTokenSerializer, LoginSerializer, RefreshSerializer, TokenPairSerializer

# Hash of a throwaway value, computed once, so unknown emails cost one hash check like known ones.
_DUMMY_HASH = make_password(secrets.token_urlsafe(32))


def _invalid_credentials():
    return Response(
        error_body("invalid_credentials", "Invalid email or password."),
        status=status.HTTP_401_UNAUTHORIZED,
    )


def _invalid_refresh_token():
    return Response(
        error_body("invalid_refresh_token", "Invalid or expired refresh token."),
        status=status.HTTP_401_UNAUTHORIZED,
    )


def _audit_failure(email, reason):
    # Never store the password (Requirement 7.2).
    record_event(None, "auth.login_failed", "user", "", {"email": email, "reason": reason})


class LoginView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"

    @extend_schema(request=LoginSerializer, responses={200: TokenPairSerializer}, auth=[])
    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"].strip().lower()
        password = serializer.validated_data["password"]

        if not settings.PROCESSIQ_LOCAL_IDP_ENABLED:
            _audit_failure(email, "local_idp_disabled")
            return _invalid_credentials()

        user = User.objects.filter(email__iexact=email).first()
        if user is None:
            check_password(password, _DUMMY_HASH)
            _audit_failure(email, "unknown_email")
            return _invalid_credentials()
        if not check_password(password, user.password):
            _audit_failure(email, "wrong_password")
            return _invalid_credentials()
        if not user.is_active:
            _audit_failure(email, "inactive_account")
            return _invalid_credentials()

        user.last_login = timezone.now()
        user.save(update_fields=["last_login"])
        record_event(user, "auth.login_succeeded", "user", user.id, {})
        refresh = RefreshToken.for_user(user)
        return Response({"access": str(refresh.access_token), "refresh": str(refresh)})


class RefreshView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    @extend_schema(request=RefreshSerializer, responses={200: AccessTokenSerializer}, auth=[])
    def post(self, request):
        serializer = RefreshSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            refresh = RefreshToken(serializer.validated_data["refresh"])
            user = User.objects.filter(id=refresh["user_id"], is_active=True).first()
        except (TokenError, KeyError, ValueError):
            return _invalid_refresh_token()
        if user is None:
            return _invalid_refresh_token()
        return Response({"access": str(refresh.access_token)})


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(request=RefreshSerializer, responses={204: None})
    def post(self, request):
        serializer = RefreshSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            refresh = RefreshToken(serializer.validated_data["refresh"])
            if str(refresh.get("user_id")) != str(request.user.id):
                return _invalid_refresh_token()
            refresh.blacklist()
        except TokenError:
            return _invalid_refresh_token()
        record_event(request.user, "auth.logout", "user", request.user.id, {})
        return Response(status=status.HTTP_204_NO_CONTENT)
