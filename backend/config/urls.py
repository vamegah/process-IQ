"""URL root. Every API route lives under /api/v1/ (Requirement 10.1).

App routes are added to `api_v1_patterns` by the tasks that build them.
Only endpoints listed in .kiro/steering/06-api-contracts.md may be added.
"""

from django.contrib import admin
from django.urls import include, path

api_v1_patterns = [
    path("", include("apps.accounts.urls")),
    path("", include("apps.organizations.urls")),
    path("", include("apps.production.urls")),
]

handler400 = "config.common.error_views.bad_request"
handler403 = "config.common.error_views.permission_denied"
handler404 = "config.common.error_views.page_not_found"
handler500 = "config.common.error_views.server_error"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/", include((api_v1_patterns, "api"), namespace="v1")),
]
