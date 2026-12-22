"""URL root. Every API route lives under /api/v1/ (Requirement 10.1).

App routes are added to `api_v1_patterns` by the tasks that build them.
Only endpoints listed in .kiro/steering/06-api-contracts.md may be added.
"""

from django.contrib import admin
from django.urls import include, path

api_v1_patterns = []

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/", include((api_v1_patterns, "api"), namespace="v1")),
]
