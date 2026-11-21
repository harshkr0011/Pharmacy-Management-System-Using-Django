import math
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsAdminUserRole, IsStaffOrAdmin
from .models import AuditLog, StockMovement
from .serializers import AuditLogSerializer, StockMovementSerializer


class StockMovementListView(APIView):
    permission_classes = [IsStaffOrAdmin]

    def get(self, request):
        medicine_id = request.query_params.get("medicineId")
        movement_type = request.query_params.get("movementType")
        page = max(1, int(request.query_params.get("page", 1)))
        limit = max(1, min(100, int(request.query_params.get("limit", 50))))

        qs = (
            StockMovement.objects.all()
            .select_related("medicine", "batch", "performed_by", "medicine__category")
            .order_by("-created_at")
        )

        if medicine_id:
            qs = qs.filter(medicine_id=medicine_id)

        if movement_type:
            qs = qs.filter(movement_type=movement_type)

        total = qs.count()
        skip = (page - 1) * limit
        movements = list(qs[skip : skip + limit])
        total_pages = math.ceil(total / limit) if total > 0 else 1

        return Response(
            {
                "success": True,
                "total": total,
                "page": page,
                "totalPages": total_pages,
                "count": len(movements),
                "movements": StockMovementSerializer(movements, many=True).data,
            },
            status=status.HTTP_200_OK,
        )


class AuditLogListView(APIView):
    permission_classes = [IsAdminUserRole]

    def get(self, request):
        action = request.query_params.get("action")
        resource_type = request.query_params.get("resourceType")
        page = max(1, int(request.query_params.get("page", 1)))
        limit = max(1, min(100, int(request.query_params.get("limit", 50))))

        qs = AuditLog.objects.all().select_related("user").order_by("-created_at")

        if action and action != "ALL":
            qs = qs.filter(action=action)

        if resource_type:
            qs = qs.filter(resource_type=resource_type)

        total = qs.count()
        skip = (page - 1) * limit
        logs = list(qs[skip : skip + limit])
        total_pages = math.ceil(total / limit) if total > 0 else 1

        return Response(
            {
                "success": True,
                "total": total,
                "page": page,
                "totalPages": total_pages,
                "count": len(logs),
                "logs": AuditLogSerializer(logs, many=True).data,
            },
            status=status.HTTP_200_OK,
        )
