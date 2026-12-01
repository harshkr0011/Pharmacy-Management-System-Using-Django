from django.db import models
from apps.common.models import TimeStampedModel


class Category(TimeStampedModel):
    name = models.CharField(max_length=255, unique=True)
    description = models.TextField(blank=True, default="")
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "catalog_category"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Medicine(TimeStampedModel):
    STATUS_CHOICES = (
        ("archived", "archived"),
        ("unarchived", "unarchived"),
    )

    name = models.CharField(max_length=255, unique=True)
    generic_name = models.CharField(max_length=255, blank=True, default="")
    manufacturer = models.CharField(max_length=255, blank=True, default="")
    category = models.ForeignKey(
        Category, null=True, blank=True, on_delete=models.SET_NULL, related_name="medicines"
    )
    category_name = models.CharField(max_length=255, blank=True, default="General")
    sku = models.CharField(max_length=100, unique=True, null=True, blank=True)
    barcode = models.CharField(max_length=100, blank=True, default="")
    description = models.TextField(blank=True, default="")
    reorder_level = models.IntegerField(default=10)
    tax_rate = models.FloatField(default=5.0)
    price = models.FloatField()
    active_ingredients = models.CharField(max_length=255, blank=True, default="")
    picture = models.CharField(
        max_length=500,
        default="https://images.unsplash.com/photo-1584308666744-24d5c474f2ae?w=400&q=80",
    )
    quantity = models.IntegerField(default=0)
    quantity_sold = models.IntegerField(default=0)
    medical_use = models.CharField(max_length=255, default="General Health")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="unarchived")
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "catalog_medicine"
        ordering = ["name"]

    def save(self, *args, **kwargs):
        if not self.sku:
            import random
            short = "".join(c for c in (self.name or "MED") if c.isalnum())[:4].upper()
            self.sku = f"MED-{short}-{random.randint(1000, 9999)}"
        if self.generic_name and not self.active_ingredients:
            self.active_ingredients = self.generic_name
        elif self.active_ingredients and not self.generic_name:
            self.generic_name = self.active_ingredients
        if self.category:
            self.category_name = self.category.name
        elif not self.category_name:
            self.category_name = "General"
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name
