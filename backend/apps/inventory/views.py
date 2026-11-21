from django.db import transaction
from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsStaffOrAdmin
from .models import Batch
from .serializers import BatchSerializer
from .services import get_inventory_alerts, sync_medicine_quantity


class BatchInventoryView(APIView):
    permission_classes = [IsStaffOrAdmin]

    def get(self, request):
        medicine_id = request.query_params.get("medicineId")
        status_filter = request.query_params.get("status")

        qs = Batch.objects.all().select_related("medicine", "supplier", "medicine__category")

        if medicine_id:
            qs = qs.filter(medicine_id=medicine_id)

        if status_filter and status_filter != "all":
            qs = qs.filter(status=status_filter)

        batches = list(qs.order_by("expiry_date"))

        return Response(
            {
                "success": True,
                "count": len(batches),
                "batches": BatchSerializer(batches, many=True).data,
            },
            status=status.HTTP_200_OK,
        )


class InventoryAlertsView(APIView):
    permission_classes = [IsStaffOrAdmin]

    def get(self, request):
        alerts = get_inventory_alerts()
        return Response({"success": True, **alerts}, status=status.HTTP_200_OK)


class InventoryAdjustView(APIView):
    permission_classes = [IsStaffOrAdmin]

    def post(self, request):
        batch_id = request.data.get("batchId")
        adjustment_type = (request.data.get("adjustmentType") or "DAMAGE").strip().upper()
        quantity_change = request.data.get("quantityChange")
        reason = (request.data.get("reason") or "").strip()

        # Requirement: Reason is strictly mandatory!
        if not reason:
            return Response(
                {
                    "success": False,
                    "message": "A valid reason is strictly mandatory for every stock adjustment.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not batch_id:
            return Response(
                {"success": False, "message": "Batch ID is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            qty_change = int(quantity_change)
        except (TypeError, ValueError):
            return Response(
                {"success": False, "message": "quantityChange must be a valid integer."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if qty_change == 0:
            return Response(
                {"success": False, "message": "quantityChange must be a non-zero number."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        with transaction.atomic():
            batch = Batch.objects.select_for_update().filter(pk=batch_id).select_related("medicine").first()
            if not batch:
                return Response(
                    {"success": False, "message": "Batch not found."},
                    status=status.HTTP_404_NOT_FOUND,
                )

            new_quantity = batch.quantity + qty_change
            if new_quantity < 0:
                return Response(
                    {
                        "success": False,
                        "message": f"Stock adjustment failed: Batch balance cannot become negative. (Current: {batch.quantity}, Adjustment: {qty_change})",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            batch.quantity = new_quantity
            if batch.quantity == 0:
                batch.status = "depleted"
            elif batch.expiry_date <= timezone.now():
                batch.status = "expired"
            else:
                batch.status = "active"

            batch.save()

            # Sync medicine total quantity
            sync_medicine_quantity(batch.medicine)

            # Record stock movement
            from apps.auditing.models import StockMovement

            movement_type_map = {
                "DAMAGE": "ADJUSTMENT_DAMAGE",
                "EXPIRED": "ADJUSTMENT_EXPIRED",
                "MANUAL": "ADJUSTMENT_MANUAL",
            }
            mov_type = movement_type_map.get(adjustment_type, "ADJUSTMENT_MANUAL")

            StockMovement.objects.create(
                medicine=batch.medicine,
                batch=batch,
                movement_type=mov_type,
                quantity=qty_change,
                balance_after=batch.quantity,
                reference_type="Adjustment",
                reference_id=str(batch.pk),
                reason=reason,
                performed_by=request.user,
            )

            # Record audit log
            from apps.auditing.services import log_audit

            log_audit(
                user=request.user,
                action="STOCK_ADJUSTMENT",
                resource_type="Batch",
                resource_id=batch.pk,
                details={
                    "batchNumber": batch.batch_number,
                    "adjustmentType": adjustment_type,
                    "quantityChange": qty_change,
                    "balanceAfter": batch.quantity,
                    "reason": reason,
                },
                request=request,
            )

        return Response(
            {
                "success": True,
                "message": "Stock adjusted successfully",
                "batch": BatchSerializer(batch).data,
            },
            status=status.HTTP_200_OK,
        )
