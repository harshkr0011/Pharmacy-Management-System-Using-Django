from django.urls import path
from . import views

urlpatterns = [
    path("inventory", views.BatchInventoryView.as_view(), name="inventory-root"),
    path("inventory/batches", views.BatchInventoryView.as_view(), name="inventory-batches"),
    path("inventory/alerts", views.InventoryAlertsView.as_view(), name="inventory-alerts"),
    path("inventory/adjust", views.InventoryAdjustView.as_view(), name="inventory-adjust"),
]
