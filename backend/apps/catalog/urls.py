from django.urls import path
from . import views

urlpatterns = [
    path("categories", views.CategoryListCreateView.as_view(), name="categories-list-create"),
    path("categories/<int:pk>", views.CategoryDetailView.as_view(), name="category-detail"),
    path("medicines", views.MedicineListView.as_view(), name="medicines-list-create"),
    path("medicines/<int:pk>", views.MedicineDetailView.as_view(), name="medicine-detail"),
]
