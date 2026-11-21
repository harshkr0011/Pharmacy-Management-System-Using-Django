from django.db import models
from django.utils import timezone
from apps.common.models import TimeStampedModel
from apps.catalog.models import Medicine
from apps.suppliers.models import Supplier


class Batch(TimeStampedModel):
    STATUS_CHOICES = (
        ("active", "active"),
        ("expired", "expired"),
        ("depleted", "depleted"),
    )

    medicine = models.ForeignKey(Medicine, on_delete=models.CASCADE, related_name="batches")
    supplier = models.ForeignKey(
        Supplier, null=True, blank=True, on_delete=models.SET_NULL, related_name="batches"
    )
    batch_number = models.CharField(max_length=100)
    quantity = models.IntegerField(default=0)
    initial_quantity = models.IntegerField()
    purchase_price = models.FloatField()
    selling_price = models.FloatField()
    expiry_date = models.DateTimeField(db_index=True)
    received_at = models.DateTimeField(default=timezone.now)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="active")

    class Meta:
        db_table = "inventory_batch"
        unique_together = ("medicine", "batch_number")
        ordering = ["expiry_date"]

    def __str__(self):
        return f"{self.medicine.name} - {self.batch_number} (Qty: {self.quantity})"
