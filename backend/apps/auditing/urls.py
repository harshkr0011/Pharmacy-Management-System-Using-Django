from django.urls import path
from . import views

urlpatterns = [
    path("stock/movements", views.StockMovementListView.as_view(), name="stock-movements"),
    path("audit-logs", views.AuditLogListView.as_view(), name="audit-logs"),
]
