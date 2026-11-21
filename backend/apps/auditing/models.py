from django.db import models
from apps.common.models import TimeStampedModel
from apps.accounts.models import User
from apps.catalog.models import Medicine
from apps.inventory.models import Batch


class StockMovement(TimeStampedModel):
    MOVEMENT_CHOICES = (
        ("PURCHASE", "PURCHASE"),
        ("SALE", "SALE"),
        ("RETURN_RESTOCK", "RETURN_RESTOCK"),
        ("ADJUSTMENT_DAMAGE", "ADJUSTMENT_DAMAGE"),
        ("ADJUSTMENT_EXPIRED", "ADJUSTMENT_EXPIRED"),
        ("ADJUSTMENT_MANUAL", "ADJUSTMENT_MANUAL"),
    )
    REFERENCE_CHOICES = (
        ("Purchase", "Purchase"),
        ("Sale", "Sale"),
        ("Return", "Return"),
        ("Adjustment", "Adjustment"),
    )

    medicine = models.ForeignKey(Medicine, on_delete=models.CASCADE, related_name="movements")
    batch = models.ForeignKey(Batch, on_delete=models.CASCADE, related_name="movements")
    movement_type = models.CharField(max_length=30, choices=MOVEMENT_CHOICES)
    quantity = models.IntegerField()
    balance_after = models.IntegerField()
    reference_type = models.CharField(max_length=20, choices=REFERENCE_CHOICES)
    reference_id = models.CharField(max_length=50, blank=True, default="")
    reason = models.TextField(blank=True, default="")
    performed_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name="stock_movements")

    class Meta:
        db_table = "auditing_stockmovement"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.movement_type} - {self.medicine.name} ({self.quantity}) -> Bal: {self.balance_after}"


class AuditLog(TimeStampedModel):
    user = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL)
    user_name = models.CharField(max_length=255, default="System")
    user_role = models.CharField(max_length=50, default="system")
    action = models.CharField(max_length=100)
    resource_type = models.CharField(max_length=100)
    resource_id = models.CharField(max_length=50, blank=True, default="")
    details = models.JSONField(default=dict, blank=True)
    ip_address = models.CharField(max_length=100, blank=True, default="")

    class Meta:
        db_table = "auditing_auditlog"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.action} on {self.resource_type}:{self.resource_id} by {self.user_name}"
