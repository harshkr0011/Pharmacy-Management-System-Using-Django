from django.urls import path
from . import views

urlpatterns = [
    path("sales", views.SaleListCreateView.as_view(), name="sales-list-create"),
    path("sales/<int:pk>", views.SaleDetailView.as_view(), name="sale-detail"),
    path("sales/<int:pk>/invoice", views.SaleInvoiceView.as_view(), name="sale-invoice"),
]
