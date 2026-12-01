from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from .models import User


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token["id"] = str(user.id)
        token["role"] = user.role
        token["email"] = user.email
        token["name"] = user.name
        return token


class UserSerializer(serializers.ModelSerializer):
    _id = serializers.CharField(source="id", read_only=True)
    isActive = serializers.BooleanField(source="is_active", read_only=True)

    class Meta:
        model = User
        fields = ["_id", "id", "name", "email", "role", "phone", "isActive", "created_at"]


class RegisterSerializer(serializers.Serializer):
    name = serializers.CharField(required=True)
    email = serializers.EmailField(required=True)
    password = serializers.CharField(required=True, write_only=True, min_length=6)
    role = serializers.ChoiceField(choices=("customer", "staff", "admin"), default="customer")
    phone = serializers.CharField(required=False, allow_blank=True, default="")
