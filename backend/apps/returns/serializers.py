from rest_framework import serializers
from apps.accounts.serializers import UserSerializer
from apps.catalog.serializers import MedicineSerializer
from apps.inventory.serializers import BatchSerializer
from .models import ReturnItem, ReturnRecord


class ReturnItemSerializer(serializers.ModelSerializer):
    _id = serializers.CharField(source="id", read_only=True)
    medicine = MedicineSerializer(read_only=True)
    batch = BatchSerializer(read_only=True)
    unitRefund = serializers.FloatField(source="unit_refund")

    class Meta:
        model = ReturnItem
        fields = [
            "_id",
            "id",
            "medicine",
            "batch",
            "quantity",
            "unitRefund",
            "subtotal",
            "reason",
            "condition",
            "restocked",
        ]


class ReturnSerializer(serializers.ModelSerializer):
    _id = serializers.CharField(source="id", read_only=True)
    invoiceNumber = serializers.CharField(source="invoice_number", read_only=True)
    totalRefund = serializers.FloatField(source="total_refund", read_only=True)
    processedBy = UserSerializer(source="processed_by", read_only=True)
    customer = UserSerializer(read_only=True)
    items = ReturnItemSerializer(many=True, read_only=True)
    createdAt = serializers.DateTimeField(source="created_at", read_only=True)

    class Meta:
        model = ReturnRecord
        fields = [
            "_id",
            "id",
            "invoiceNumber",
            "totalRefund",
            "reason",
            "status",
            "processedBy",
            "customer",
            "items",
            "createdAt",
            "updated_at",
        ]
