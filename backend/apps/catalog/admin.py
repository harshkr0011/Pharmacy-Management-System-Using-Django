from django.contrib import admin
from .models import Category, Medicine


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "is_active", "created_at")
    list_filter = ("is_active",)
    search_fields = ("name", "description")


@admin.register(Medicine)
class MedicineAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "name",
        "generic_name",
        "category",
        "price",
        "quantity",
        "reorder_level",
        "status",
        "is_active",
    )
    list_filter = ("status", "is_active", "category")
    search_fields = ("name", "generic_name", "sku", "barcode")
    ordering = ("name",)
