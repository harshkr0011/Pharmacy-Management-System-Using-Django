from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import User
from .permissions import IsAdminUserRole, IsAuthenticatedAnyRole
from .serializers import CustomTokenObtainPairSerializer, RegisterSerializer, UserSerializer


def get_tokens_for_user(user):
    refresh = CustomTokenObtainPairSerializer.get_token(user)
    return {
        "refresh": str(refresh),
        "access": str(refresh.access_token),
    }


class AuthRegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        if not serializer.is_valid():
            err_msg = "; ".join([f"{k}: {v[0]}" for k, v in serializer.errors.items()])
            return Response({"success": False, "message": err_msg}, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data
        email = data["email"].lower().strip()
        name = data["name"].strip()
        password = data["password"]
        role = data.get("role", "customer")
        phone = data.get("phone", "")

        if User.objects.filter(email=email).exists():
            return Response(
                {"success": False, "message": "A user with this email already exists."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user_role = "customer"
        if role == "staff":
            user_role = "staff"
        elif role == "admin":
            # Bootstrap first admin, or created by an authenticated admin
            if User.objects.count() == 0:
                user_role = "admin"
            elif getattr(request, "user", None) and request.user.is_authenticated and request.user.role == "admin":
                user_role = "admin"

        user = User.objects.create_user(
            email=email,
            password=password,
            name=name,
            role=user_role,
            phone=phone,
        )

        tokens = get_tokens_for_user(user)

        # Audit log if auditing app exists
        try:
            from apps.auditing.services import log_audit
            log_audit(
                user=user,
                action="USER_REGISTER",
                resource_type="User",
                resource_id=user.pk,
                details={"email": user.email, "role": user.role},
                request=request,
            )
        except Exception:
            pass

        return Response(
            {
                "success": True,
                "message": "Registration successful",
                "token": tokens["access"],
                "refreshToken": tokens["refresh"],
                "user": UserSerializer(user).data,
            },
            status=status.HTTP_201_CREATED,
        )


class AuthLoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        raw_email = request.data.get("email")
        email = raw_email.strip().lower() if isinstance(raw_email, str) else ""
        password = request.data.get("password")

        if not email or not isinstance(password, str) or not password:
            return Response(
                {"success": False, "message": "Email and password are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user = User.objects.filter(email=email).first()
        if not user or not user.check_password(password):
            return Response(
                {"success": False, "message": "Invalid email or password."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        if not user.is_active:
            return Response(
                {"success": False, "message": "Your account has been deactivated."},
                status=status.HTTP_403_FORBIDDEN,
            )

        tokens = get_tokens_for_user(user)

        try:
            from apps.auditing.services import log_audit
            log_audit(
                user=user,
                action="USER_LOGIN",
                resource_type="User",
                resource_id=user.pk,
                details={"email": user.email, "role": user.role},
                request=request,
            )
        except Exception:
            pass

        return Response(
            {
                "success": True,
                "message": "Login successful",
                "token": tokens["access"],
                "refreshToken": tokens["refresh"],
                "user": UserSerializer(user).data,
            },
            status=status.HTTP_200_OK,
        )


class AuthProfileView(APIView):
    permission_classes = [IsAuthenticatedAnyRole]

    def get(self, request):
        return Response(
            {
                "success": True,
                "user": UserSerializer(request.user).data,
            },
            status=status.HTTP_200_OK,
        )


class UserListView(APIView):
    permission_classes = [IsAdminUserRole]

    def get(self, request):
        users = User.objects.all().order_by("-created_at")
        return Response(
            {
                "success": True,
                "count": users.count(),
                "users": UserSerializer(users, many=True).data,
            },
            status=status.HTTP_200_OK,
        )
