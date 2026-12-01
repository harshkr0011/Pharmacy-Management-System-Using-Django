from rest_framework import serializers
from .models import Category, Medicine


class CategorySerializer(serializers.ModelSerializer):
    _id = serializers.CharField(source="id", read_only=True)
    isActive = serializers.BooleanField(source="is_active", default=True, required=False)

    class Meta:
        model = Category
        fields = ["_id", "id", "name", "description", "isActive", "created_at", "updated_at"]


class MedicineSerializer(serializers.ModelSerializer):
    _id = serializers.CharField(source="id", read_only=True)
    genericName = serializers.CharField(source="generic_name", required=False, allow_blank=True)
    categoryName = serializers.CharField(source="category_name", required=False, allow_blank=True)
    category = CategorySerializer(read_only=True)
    categoryId = serializers.PrimaryKeyRelatedField(
        queryset=Category.objects.all(),
        source="category",
        required=False,
        allow_null=True,
        write_only=True,
    )
    reorderLevel = serializers.IntegerField(source="reorder_level", required=False, min_value=0)
    taxRate = serializers.FloatField(source="tax_rate", required=False, min_value=0)
    price = serializers.FloatField(min_value=0)
    medicalUse = serializers.CharField(source="medical_use", required=False, allow_blank=True)
    MedicalUse = serializers.CharField(source="medical_use", read_only=True)
    activeIngredients = serializers.CharField(source="active_ingredients", required=False, allow_blank=True)
    isActive = serializers.BooleanField(source="is_active", default=True, required=False)
    Status = serializers.CharField(source="status", required=False)
    Quantity = serializers.IntegerField(source="quantity", read_only=True)
    QuantitySold = serializers.IntegerField(source="quantity_sold", read_only=True)

    eligibleStock = serializers.IntegerField(read_only=True, default=0)
    batchCount = serializers.IntegerField(read_only=True, default=0)
    nearestExpiry = serializers.DateTimeField(read_only=True, allow_null=True, default=None)
    isLowStock = serializers.BooleanField(read_only=True, default=False)

    class Meta:
        model = Medicine
        fields = [
            "_id",
            "id",
            "name",
            "genericName",
            "manufacturer",
            "category",
            "categoryId",
            "categoryName",
            "sku",
            "barcode",
            "description",
            "reorderLevel",
            "taxRate",
            "price",
            "activeIngredients",
            "picture",
            "Quantity",
            "QuantitySold",
            "medicalUse",
            "MedicalUse",
            "Status",
            "isActive",
            "eligibleStock",
            "batchCount",
            "nearestExpiry",
            "isLowStock",
            "created_at",
            "updated_at",
        ]

    def to_internal_value(self, data):
        data = data.copy() if hasattr(data, "copy") else dict(data)
        if "category" in data and "categoryId" not in data:
            cat_val = data["category"]
            if isinstance(cat_val, dict):
                data["categoryId"] = cat_val.get("id") or cat_val.get("_id")
            elif isinstance(cat_val, str) and not cat_val.strip():
                data["categoryId"] = None
            else:
                data["categoryId"] = cat_val
        if "category_id" in data and "categoryId" not in data:
            data["categoryId"] = data["category_id"]

        alias_map = {
            "MedicalUse": "medicalUse",
            "medical_use": "medicalUse",
            "generic_name": "genericName",
            "category_name": "categoryName",
            "reorder_level": "reorderLevel",
            "tax_rate": "taxRate",
            "active_ingredients": "activeIngredients",
            "is_active": "isActive",
            "status": "Status",
        }
        for src_key, dst_key in alias_map.items():
            if src_key in data and dst_key not in data:
                data[dst_key] = data[src_key]

        if "sku" in data and not data["sku"]:
            data.pop("sku", None)
        return super().to_internal_value(data)
