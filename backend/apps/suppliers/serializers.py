from rest_framework import serializers
from .models import Supplier


class SupplierSerializer(serializers.ModelSerializer):
    _id = serializers.CharField(source="id", read_only=True)
    contactPerson = serializers.CharField(source="contact_person", required=False, allow_blank=True)
    isActive = serializers.BooleanField(source="is_active", default=True, required=False)

    class Meta:
        model = Supplier
        fields = [
            "_id",
            "id",
            "name",
            "contactPerson",
            "email",
            "phone",
            "address",
            "isActive",
            "created_at",
            "updated_at",
        ]
