from django.contrib import admin
from .models import Batch


@admin.register(Batch)
class BatchAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "medicine",
        "batch_number",
        "quantity",
        "initial_quantity",
        "purchase_price",
        "selling_price",
        "expiry_date",
        "status",
    )
    list_filter = ("status", "expiry_date")
    search_fields = ("batch_number", "medicine__name")
    ordering = ("expiry_date",)
