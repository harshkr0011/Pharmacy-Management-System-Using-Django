from django.contrib import admin
from .models import Purchase, PurchaseItem


class PurchaseItemInline(admin.TabularInline):
    model = PurchaseItem
    extra = 0


@admin.register(Purchase)
class PurchaseAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "purchase_number",
        "supplier",
        "subtotal",
        "tax_amount",
        "total_amount",
        "status",
        "purchase_date",
    )
    list_filter = ("status", "purchase_date")
    search_fields = ("purchase_number", "supplier__name")
    inlines = [PurchaseItemInline]
