from django.urls import path
from . import views

urlpatterns = [
    path("reports/dashboard", views.ReportDashboardView.as_view(), name="report-dashboard"),
    path("reports/sales", views.ReportSalesView.as_view(), name="report-sales"),
    path("reports/stock", views.ReportStockView.as_view(), name="report-stock"),
    path("reports/expiry", views.ReportExpiryView.as_view(), name="report-expiry"),
]
