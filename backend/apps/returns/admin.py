from django.contrib import admin
from .models import ReturnRecord, ReturnItem


class ReturnItemInline(admin.TabularInline):
    model = ReturnItem
    extra = 0


@admin.register(ReturnRecord)
class ReturnRecordAdmin(admin.ModelAdmin):
    list_display = ("id", "invoice_number", "total_refund", "status", "created_at")
    list_filter = ("status", "created_at")
    search_fields = ("invoice_number", "reason")
    inlines = [ReturnItemInline]
