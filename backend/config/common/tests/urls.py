"""Test-only views that raise each kind of error. Used via @pytest.mark.urls; never mounted in config/urls.py."""

from django.http import Http404
from django.urls import path
from rest_framework import exceptions, serializers
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView


class _NameSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=10)


class OkView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        return Response({"ok": True})


class ValidationView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = _NameSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(serializer.data)


class ProtectedView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response({"ok": True})


class ForbiddenView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        raise exceptions.PermissionDenied()


class DjangoNotFoundView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        raise Http404("No such thing")


class CrashView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        raise RuntimeError("secret internal detail")


def plain_crash(request):
    raise RuntimeError("secret internal detail")


handler500 = "config.common.error_views.server_error"

urlpatterns = [
    path("plain-crash/", plain_crash),
    path("ok/", OkView.as_view()),
    path("validation/", ValidationView.as_view()),
    path("protected/", ProtectedView.as_view()),
    path("forbidden/", ForbiddenView.as_view()),
    path("not-found/", DjangoNotFoundView.as_view()),
    path("crash/", CrashView.as_view()),
]
