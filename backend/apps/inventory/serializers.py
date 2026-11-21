import math
from django.utils import timezone
from rest_framework import serializers
from apps.catalog.serializers import MedicineSerializer
from apps.suppliers.serializers import SupplierSerializer
from .models import Batch


class BatchSerializer(serializers.ModelSerializer):
    _id = serializers.CharField(source="id", read_only=True)
    batchNumber = serializers.CharField(source="batch_number")
    initialQuantity = serializers.IntegerField(source="initial_quantity")
    purchasePrice = serializers.FloatField(source="purchase_price")
    sellingPrice = serializers.FloatField(source="selling_price")
    expiryDate = serializers.DateTimeField(source="expiry_date")
    receivedAt = serializers.DateTimeField(source="received_at")
    medicine = MedicineSerializer(read_only=True)
    medicineId = serializers.IntegerField(source="medicine_id", write_only=True, required=False)
    supplier = SupplierSerializer(read_only=True)
    supplierId = serializers.IntegerField(source="supplier_id", write_only=True, required=False, allow_null=True)

    isExpired = serializers.SerializerMethodField()
    daysUntilExpiry = serializers.SerializerMethodField()
    expiryStatus = serializers.SerializerMethodField()

    class Meta:
        model = Batch
        fields = [
            "_id",
            "id",
            "batchNumber",
            "quantity",
            "initialQuantity",
            "purchasePrice",
            "sellingPrice",
            "expiryDate",
            "receivedAt",
            "status",
            "medicine",
            "medicineId",
            "supplier",
            "supplierId",
            "isExpired",
            "daysUntilExpiry",
            "expiryStatus",
            "created_at",
            "updated_at",
        ]

    def get_isExpired(self, obj):
        return obj.expiry_date <= timezone.now()

    def get_daysUntilExpiry(self, obj):
        now = timezone.now()
        diff = obj.expiry_date - now
        return math.ceil(diff.total_seconds() / 86400)

    def get_expiryStatus(self, obj):
        now = timezone.now()
        if obj.expiry_date <= now:
            return "EXPIRED"
        days = math.ceil((obj.expiry_date - now).total_seconds() / 86400)
        if days <= 30:
            return "CRITICAL"
        if days <= 60:
            return "WARNING"
        return "HEALTHY"
