from rest_framework import serializers
from apps.accounts.serializers import UserSerializer
from apps.catalog.serializers import MedicineSerializer
from .models import AuditLog, StockMovement


class StockMovementBatchSerializer(serializers.Serializer):
    _id = serializers.CharField(source="id", read_only=True)
    batchNumber = serializers.CharField(source="batch_number", read_only=True)
    expiryDate = serializers.DateTimeField(source="expiry_date", read_only=True)


class StockMovementSerializer(serializers.ModelSerializer):
    _id = serializers.CharField(source="id", read_only=True)
    movementType = serializers.CharField(source="movement_type")
    balanceAfter = serializers.IntegerField(source="balance_after")
    referenceType = serializers.CharField(source="reference_type")
    referenceId = serializers.CharField(source="reference_id")
    medicine = MedicineSerializer(read_only=True)
    batch = StockMovementBatchSerializer(read_only=True)
    performedBy = UserSerializer(source="performed_by", read_only=True)

    class Meta:
        model = StockMovement
        fields = [
            "_id",
            "id",
            "medicine",
            "batch",
            "movementType",
            "quantity",
            "balanceAfter",
            "referenceType",
            "referenceId",
            "reason",
            "performedBy",
            "created_at",
        ]


class AuditLogSerializer(serializers.ModelSerializer):
    _id = serializers.CharField(source="id", read_only=True)
    userName = serializers.CharField(source="user_name")
    userRole = serializers.CharField(source="user_role")
    resourceType = serializers.CharField(source="resource_type")
    resourceId = serializers.CharField(source="resource_id")
    ipAddress = serializers.CharField(source="ip_address")
    createdAt = serializers.DateTimeField(source="created_at")
    user = UserSerializer(read_only=True)

    class Meta:
        model = AuditLog
        fields = [
            "_id",
            "id",
            "user",
            "userName",
            "userRole",
            "action",
            "resourceType",
            "resourceId",
            "details",
            "ipAddress",
            "createdAt",
        ]
