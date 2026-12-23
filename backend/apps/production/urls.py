from django.urls import path

from .views import ProductionLineListCreateView, WorkstationListCreateView

urlpatterns = [
    path("production/lines/", ProductionLineListCreateView.as_view(), name="production-lines"),
    path("production/workstations/", WorkstationListCreateView.as_view(), name="production-workstations"),
]
