from rest_framework import serializers
from apps.accounts.serializers import UserSerializer
from apps.catalog.serializers import MedicineSerializer
from .models import Sale, SaleItem, SaleItemAllocation


class SaleItemAllocationSerializer(serializers.ModelSerializer):
    batch = serializers.CharField(source="batch_id", read_only=True)
    batchNumber = serializers.CharField(source="batch_number", read_only=True)
    purchasePrice = serializers.FloatField(source="purchase_price", read_only=True)
    sellingPrice = serializers.FloatField(source="selling_price", read_only=True)
    expiryDate = serializers.DateTimeField(source="expiry_date", read_only=True)

    class Meta:
        model = SaleItemAllocation
        fields = [
            "batch",
            "batchNumber",
            "quantity",
            "expiryDate",
            "purchasePrice",
            "sellingPrice",
        ]


class SaleItemSerializer(serializers.ModelSerializer):
    _id = serializers.CharField(source="id", read_only=True)
    medicine = MedicineSerializer(read_only=True)
    medicineId = serializers.CharField(source="medicine_id", read_only=True)
    medicineName = serializers.CharField(source="medicine_name", read_only=True)
    unitPrice = serializers.FloatField(source="unit_price", read_only=True)
    taxRate = serializers.FloatField(source="tax_rate", read_only=True)
    batchAllocations = SaleItemAllocationSerializer(source="batch_allocations", many=True, read_only=True)

    class Meta:
        model = SaleItem
        fields = [
            "_id",
            "id",
            "medicine",
            "medicineId",
            "medicineName",
            "quantity",
            "unitPrice",
            "taxRate",
            "subtotal",
            "batchAllocations",
        ]


class SaleSerializer(serializers.ModelSerializer):
    _id = serializers.CharField(source="id", read_only=True)
    invoiceNumber = serializers.CharField(source="invoice_number", read_only=True)
    customer = UserSerializer(read_only=True)
    customerInfo = serializers.SerializerMethodField()
    taxAmount = serializers.FloatField(source="tax_amount", read_only=True)
    totalAmount = serializers.FloatField(source="total_amount", read_only=True)
    paymentMethod = serializers.CharField(source="payment_method", read_only=True)
    idempotencyKey = serializers.CharField(source="idempotency_key", read_only=True)
    createdBy = UserSerializer(source="created_by", read_only=True)
    items = SaleItemSerializer(many=True, read_only=True)
    createdAt = serializers.DateTimeField(source="created_at", read_only=True)

    class Meta:
        model = Sale
        fields = [
            "_id",
            "id",
            "invoiceNumber",
            "customer",
            "customerInfo",
            "subtotal",
            "taxAmount",
            "discount",
            "totalAmount",
            "paymentMethod",
            "status",
            "idempotencyKey",
            "createdBy",
            "items",
            "createdAt",
            "updated_at",
        ]

    def get_customerInfo(self, obj):
        return {
            "name": obj.customer_name,
            "email": obj.customer_email,
            "phone": obj.customer_phone,
        }
