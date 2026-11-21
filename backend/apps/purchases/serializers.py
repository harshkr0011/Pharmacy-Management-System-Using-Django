from rest_framework import serializers
from apps.accounts.serializers import UserSerializer
from apps.catalog.serializers import MedicineSerializer
from apps.suppliers.serializers import SupplierSerializer
from .models import Purchase, PurchaseItem


class PurchaseItemSerializer(serializers.ModelSerializer):
    _id = serializers.CharField(source="id", read_only=True)
    medicine = MedicineSerializer(read_only=True)
    medicineId = serializers.IntegerField(source="medicine_id", write_only=True, required=False)
    batchNumber = serializers.CharField(source="batch_number")
    purchasePrice = serializers.FloatField(source="purchase_price")
    sellingPrice = serializers.FloatField(source="selling_price")
    expiryDate = serializers.DateTimeField(source="expiry_date")

    class Meta:
        model = PurchaseItem
        fields = [
            "_id",
            "id",
            "medicine",
            "medicineId",
            "batchNumber",
            "quantity",
            "purchasePrice",
            "sellingPrice",
            "expiryDate",
            "subtotal",
        ]


class PurchaseSerializer(serializers.ModelSerializer):
    _id = serializers.CharField(source="id", read_only=True)
    purchaseNumber = serializers.CharField(source="purchase_number")
    taxAmount = serializers.FloatField(source="tax_amount")
    totalAmount = serializers.FloatField(source="total_amount")
    purchaseDate = serializers.DateTimeField(source="purchase_date")
    supplier = SupplierSerializer(read_only=True)
    supplierId = serializers.IntegerField(source="supplier_id", write_only=True, required=False)
    createdBy = UserSerializer(source="created_by", read_only=True)
    items = PurchaseItemSerializer(many=True, read_only=True)

    class Meta:
        model = Purchase
        fields = [
            "_id",
            "id",
            "purchaseNumber",
            "supplier",
            "supplierId",
            "subtotal",
            "taxAmount",
            "totalAmount",
            "status",
            "purchaseDate",
            "notes",
            "createdBy",
            "items",
            "created_at",
            "updated_at",
        ]
