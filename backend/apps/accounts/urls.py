from django.urls import path

from .auth_views import LoginView, LogoutView, RefreshView

from .views import MeView, RoleListView, UserListView

urlpatterns = [
    path("users/me/", MeView.as_view(), name="users-me"),
    path("users/", UserListView.as_view(), name="users-list"),
    path("roles/", RoleListView.as_view(), name="roles-list"),
    path("auth/login/", LoginView.as_view(), name="auth-login"),
    path("auth/refresh/", RefreshView.as_view(), name="auth-refresh"),
    path("auth/logout/", LogoutView.as_view(), name="auth-logout"),
]
