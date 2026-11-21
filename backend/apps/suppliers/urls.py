from django.urls import path
from . import views

urlpatterns = [
    path("suppliers", views.SupplierListCreateView.as_view(), name="suppliers-list-create"),
    path("suppliers/<int:pk>", views.SupplierDetailView.as_view(), name="supplier-detail"),
    path("suppliers/<int:pk>/purchases", views.SupplierPurchasesView.as_view(), name="supplier-purchases"),
]
