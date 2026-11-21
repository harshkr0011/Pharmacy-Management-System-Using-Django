from django.db import models
from apps.common.models import TimeStampedModel
from apps.accounts.models import User
from apps.catalog.models import Medicine
from apps.inventory.models import Batch


class Sale(TimeStampedModel):
    PAYMENT_CHOICES = (
        ("cash", "cash"),
        ("card", "card"),
        ("upi", "upi"),
        ("wallet", "wallet"),
    )
    STATUS_CHOICES = (
        ("completed", "completed"),
        ("cancelled", "cancelled"),
        ("refunded", "refunded"),
        ("partially_refunded", "partially_refunded"),
    )

    invoice_number = models.CharField(max_length=100, unique=True)
    customer = models.ForeignKey(
        User, null=True, blank=True, on_delete=models.SET_NULL, related_name="sales"
    )
    customer_name = models.CharField(max_length=255, default="Walk-in Customer")
    customer_email = models.CharField(max_length=255, blank=True, default="")
    customer_phone = models.CharField(max_length=50, blank=True, default="")
    subtotal = models.FloatField()
    tax_amount = models.FloatField(default=0)
    discount = models.FloatField(default=0)
    total_amount = models.FloatField()
    payment_method = models.CharField(max_length=20, choices=PAYMENT_CHOICES, default="cash")
    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default="completed")
    idempotency_key = models.CharField(max_length=255, unique=True, null=True, blank=True)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name="created_sales")

    class Meta:
        db_table = "sales_sale"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.invoice_number} - ₹{self.total_amount} ({self.status})"


class SaleItem(models.Model):
    sale = models.ForeignKey(Sale, on_delete=models.CASCADE, related_name="items")
    medicine = models.ForeignKey(Medicine, on_delete=models.CASCADE)
    medicine_name = models.CharField(max_length=255)
    quantity = models.IntegerField()
    unit_price = models.FloatField()
    tax_rate = models.FloatField(default=0)
    subtotal = models.FloatField()

    class Meta:
        db_table = "sales_saleitem"

    def __str__(self):
        return f"{self.medicine_name} x {self.quantity}"


class SaleItemAllocation(models.Model):
    sale_item = models.ForeignKey(
        SaleItem, on_delete=models.CASCADE, related_name="batch_allocations"
    )
    batch = models.ForeignKey(Batch, on_delete=models.CASCADE)
    batch_number = models.CharField(max_length=100)
    quantity = models.IntegerField()
    expiry_date = models.DateTimeField()
    purchase_price = models.FloatField()
    selling_price = models.FloatField()

    class Meta:
        db_table = "sales_saleitemallocation"

    def __str__(self):
        return f"Batch {self.batch_number}: {self.quantity} units"
