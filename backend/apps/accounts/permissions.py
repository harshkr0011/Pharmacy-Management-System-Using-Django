from rest_framework.permissions import BasePermission
from rest_framework.exceptions import PermissionDenied, NotAuthenticated


class IsAdminUserRole(BasePermission):
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            raise NotAuthenticated("Authentication required. No token provided.")
        if request.user.role != "admin":
            raise PermissionDenied(
                f"Forbidden: Access denied for role '{request.user.role}'. Required: [admin]"
            )
        return True


class IsStaffOrAdmin(BasePermission):
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            raise NotAuthenticated("Authentication required. No token provided.")
        if request.user.role not in ["admin", "staff"]:
            raise PermissionDenied(
                f"Forbidden: Access denied for role '{request.user.role}'. Required: [admin, staff]"
            )
        return True


class IsAuthenticatedAnyRole(BasePermission):
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            raise NotAuthenticated("Authentication required. No token provided.")
        return True
