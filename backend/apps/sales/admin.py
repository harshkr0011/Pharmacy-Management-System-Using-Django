from django.contrib import admin
from .models import Sale, SaleItem, SaleItemAllocation


class SaleItemInline(admin.TabularInline):
    model = SaleItem
    extra = 0


@admin.register(Sale)
class SaleAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "invoice_number",
        "customer_name",
        "total_amount",
        "payment_method",
        "status",
        "created_at",
    )
    list_filter = ("status", "payment_method", "created_at")
    search_fields = ("invoice_number", "customer_name", "customer_phone")
    inlines = [SaleItemInline]
    ordering = ("-created_at",)


@admin.register(SaleItemAllocation)
class SaleItemAllocationAdmin(admin.ModelAdmin):
    list_display = ("id", "sale_item", "batch", "quantity", "selling_price")
    search_fields = ("batch__batch_number", "sale_item__medicine_name")
