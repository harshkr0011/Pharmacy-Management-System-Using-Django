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
    categoryId = serializers.IntegerField(source="category_id", required=False, allow_null=True, write_only=True)
    reorderLevel = serializers.IntegerField(source="reorder_level", required=False)
    taxRate = serializers.FloatField(source="tax_rate", required=False)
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
        if "category" in data and data["category"] is not None:
            cat_val = data["category"]
            if isinstance(cat_val, dict):
                data["category_id"] = cat_val.get("id") or cat_val.get("_id")
            elif str(cat_val).isdigit():
                data["category_id"] = int(cat_val)
            elif isinstance(cat_val, str) and not cat_val.strip():
                data["category_id"] = None
        if "MedicalUse" in data and "medical_use" not in data:
            data["medical_use"] = data["MedicalUse"]
        if "medicalUse" in data and "medical_use" not in data:
            data["medical_use"] = data["medicalUse"]
        if "genericName" in data and "generic_name" not in data:
            data["generic_name"] = data["genericName"]
        if "categoryName" in data and "category_name" not in data:
            data["category_name"] = data["categoryName"]
        if "reorderLevel" in data and "reorder_level" not in data:
            data["reorder_level"] = data["reorderLevel"]
        if "taxRate" in data and "tax_rate" not in data:
            data["tax_rate"] = data["taxRate"]
        if "activeIngredients" in data and "active_ingredients" not in data:
            data["active_ingredients"] = data["activeIngredients"]
        if "isActive" in data and "is_active" not in data:
            data["is_active"] = data["isActive"]
        if "Status" in data and "status" not in data:
            data["status"] = data["Status"]
        if "sku" in data and not data["sku"]:
            data.pop("sku", None)
        return super().to_internal_value(data)
