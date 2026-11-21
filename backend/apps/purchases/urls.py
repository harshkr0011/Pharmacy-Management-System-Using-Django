from django.urls import path
from . import views

urlpatterns = [
    path("purchases", views.PurchaseListCreateView.as_view(), name="purchases-list-create"),
    path("purchases/<int:pk>", views.PurchaseDetailView.as_view(), name="purchase-detail"),
]
