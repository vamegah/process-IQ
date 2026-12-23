from django.urls import path

from .views import (
    ProductFamilyListCreateView,
    ProductionLineListCreateView,
    ProductionOrderListCreateView,
    ProductListCreateView,
    WorkstationListCreateView,
)

urlpatterns = [
    path("production/lines/", ProductionLineListCreateView.as_view(), name="production-lines"),
    path("production/workstations/", WorkstationListCreateView.as_view(), name="production-workstations"),
    path("production/products/", ProductListCreateView.as_view(), name="production-products"),
    path("production/product-families/", ProductFamilyListCreateView.as_view(), name="production-product-families"),
    path("production/orders/", ProductionOrderListCreateView.as_view(), name="production-orders"),
]
