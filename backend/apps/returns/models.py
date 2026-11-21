from django.db import models
from apps.common.models import TimeStampedModel
from apps.accounts.models import User
from apps.catalog.models import Medicine
from apps.inventory.models import Batch
from apps.sales.models import Sale


class ReturnRecord(TimeStampedModel):
    STATUS_CHOICES = (("completed", "completed"), ("rejected", "rejected"))

    sale = models.ForeignKey(Sale, on_delete=models.CASCADE, related_name="returns")
    invoice_number = models.CharField(max_length=100)
    customer = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL)
    total_refund = models.FloatField()
    reason = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="completed")
    processed_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name="processed_returns")

    class Meta:
        db_table = "returns_returnrecord"
        ordering = ["-created_at"]

    def __str__(self):
        return f"Return for {self.invoice_number} (₹{self.total_refund})"


class ReturnItem(models.Model):
    CONDITION_CHOICES = (("sellable", "sellable"), ("damaged", "damaged"), ("expired", "expired"))

    return_record = models.ForeignKey(
        ReturnRecord, on_delete=models.CASCADE, related_name="items"
    )
    medicine = models.ForeignKey(Medicine, on_delete=models.CASCADE)
    batch = models.ForeignKey(Batch, on_delete=models.CASCADE)
    quantity = models.IntegerField()
    unit_refund = models.FloatField()
    subtotal = models.FloatField()
    reason = models.TextField()
    condition = models.CharField(max_length=20, choices=CONDITION_CHOICES, default="sellable")
    restocked = models.BooleanField(default=False)

    class Meta:
        db_table = "returns_returnitem"

    def __str__(self):
        return f"{self.medicine.name} (Batch {self.batch.batch_number}) x {self.quantity}"
