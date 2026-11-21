from django.contrib import admin
from .models import StockMovement, AuditLog


@admin.register(StockMovement)
class StockMovementAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "medicine",
        "batch",
        "movement_type",
        "quantity",
        "balance_after",
        "reference_type",
        "created_at",
    )
    list_filter = ("movement_type", "reference_type", "created_at")
    search_fields = ("medicine__name", "batch__batch_number", "reason")
    ordering = ("-created_at",)


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "action",
        "resource_type",
        "resource_id",
        "user_name",
        "user_role",
        "ip_address",
        "created_at",
    )
    list_filter = ("action", "resource_type", "user_role")
    search_fields = ("action", "user_name", "resource_type", "resource_id")
    ordering = ("-created_at",)
