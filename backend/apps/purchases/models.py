from django.db import models
from django.utils import timezone
from apps.common.models import TimeStampedModel
from apps.accounts.models import User
from apps.suppliers.models import Supplier
from apps.catalog.models import Medicine


class Purchase(TimeStampedModel):
    STATUS_CHOICES = (
        ("received", "received"),
        ("cancelled", "cancelled"),
    )

    supplier = models.ForeignKey(Supplier, on_delete=models.CASCADE, related_name="purchases")
    purchase_number = models.CharField(max_length=100, unique=True)
    subtotal = models.FloatField()
    tax_amount = models.FloatField(default=0)
    total_amount = models.FloatField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="received")
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name="purchases")
    purchase_date = models.DateTimeField(default=timezone.now)
    notes = models.TextField(blank=True, default="")

    class Meta:
        db_table = "purchases_purchase"
        ordering = ["-purchase_date"]

    def __str__(self):
        return f"{self.purchase_number} - {self.supplier.name}"


class PurchaseItem(models.Model):
    purchase = models.ForeignKey(Purchase, on_delete=models.CASCADE, related_name="items")
    medicine = models.ForeignKey(Medicine, on_delete=models.CASCADE)
    batch_number = models.CharField(max_length=100)
    quantity = models.IntegerField()
    purchase_price = models.FloatField()
    selling_price = models.FloatField()
    expiry_date = models.DateTimeField()
    subtotal = models.FloatField()

    class Meta:
        db_table = "purchases_purchaseitem"

    def __str__(self):
        return f"{self.medicine.name} ({self.batch_number}) x {self.quantity}"
