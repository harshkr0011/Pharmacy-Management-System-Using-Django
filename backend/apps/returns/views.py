from django.db import transaction
from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsStaffOrAdmin
from apps.catalog.models import Medicine
from apps.inventory.models import Batch
from apps.inventory.services import sync_medicine_quantity
from apps.sales.models import Sale
from .models import ReturnItem, ReturnRecord
from .serializers import ReturnSerializer


class ReturnListCreateView(APIView):
    permission_classes = [IsStaffOrAdmin]

    def get(self, request):
        returns = (
            ReturnRecord.objects.all()
            .select_related("customer", "processed_by")
            .prefetch_related(
                "items__medicine",
                "items__medicine__category",
                "items__batch",
            )
            .order_by("-created_at")
        )
        return Response(
            {
                "success": True,
                "count": returns.count(),
                "returns": ReturnSerializer(returns, many=True).data,
            },
            status=status.HTTP_200_OK,
        )

    def post(self, request):
        sale_id = request.data.get("saleId")
        items = request.data.get("items")
        overall_reason = (request.data.get("reason") or "").strip()

        # Strict validation: Overall reason is strictly mandatory!
        if not overall_reason:
            return Response(
                {
                    "success": False,
                    "message": "A general return reason is strictly mandatory.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not sale_id:
            return Response(
                {"success": False, "message": "Sale ID is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not items or not isinstance(items, list) or len(items) == 0:
            return Response(
                {"success": False, "message": "At least one return item is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        sale = Sale.objects.filter(pk=sale_id).first()
        if not sale:
            return Response(
                {"success": False, "message": "Sale record not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        with transaction.atomic():
            total_refund = 0
            processed_items = []

            for item in items:
                medicine_id = item.get("medicineId") or item.get("medicine")
                batch_id = item.get("batchId") or item.get("batch")
                quantity = int(item.get("quantity") or 0)
                unit_refund = float(item.get("unitRefund") or 0)
                item_reason = (item.get("reason") or "").strip()
                condition = (item.get("condition") or "sellable").strip().lower()
                restock = bool(item.get("restock") or item.get("restocked"))

                # Strict validation: Every item-level reason is mandatory
                if not item_reason:
                    return Response(
                        {
                            "success": False,
                            "message": "Every returned item must include an item-level reason.",
                        },
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                if quantity <= 0:
                    return Response(
                        {
                            "success": False,
                            "message": "Return quantity must be greater than zero.",
                        },
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                medicine = Medicine.objects.filter(pk=medicine_id).first()
                batch = Batch.objects.filter(pk=batch_id).first()

                if not medicine or not batch:
                    return Response(
                        {"success": False, "message": "Invalid medicine or batch for return."},
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                subtotal = quantity * unit_refund
                total_refund += subtotal
                should_restock = condition == "sellable" and restock

                processed_items.append(
                    {
                        "medicine": medicine,
                        "batch": batch,
                        "quantity": quantity,
                        "unit_refund": unit_refund,
                        "subtotal": subtotal,
                        "reason": item_reason,
                        "condition": condition,
                        "restocked": should_restock,
                    }
                )

            return_record = ReturnRecord.objects.create(
                sale=sale,
                invoice_number=sale.invoice_number,
                customer=sale.customer,
                total_refund=round(total_refund, 2),
                reason=overall_reason,
                status="completed",
                processed_by=request.user,
            )

            from apps.auditing.models import StockMovement

            for pi in processed_items:
                ReturnItem.objects.create(
                    return_record=return_record,
                    medicine=pi["medicine"],
                    batch=pi["batch"],
                    quantity=pi["quantity"],
                    unit_refund=pi["unit_refund"],
                    subtotal=pi["subtotal"],
                    reason=pi["reason"],
                    condition=pi["condition"],
                    restocked=pi["restocked"],
                )

                if pi["restocked"]:
                    batch = pi["batch"]
                    batch.quantity += pi["quantity"]
                    if batch.quantity > 0 and batch.expiry_date > timezone.now():
                        batch.status = "active"
                    batch.save()

                    sync_medicine_quantity(pi["medicine"])

                    StockMovement.objects.create(
                        medicine=pi["medicine"],
                        batch=batch,
                        movement_type="RETURN_RESTOCK",
                        quantity=pi["quantity"],
                        balance_after=batch.quantity,
                        reference_type="Return",
                        reference_id=str(return_record.pk),
                        reason=f"Return {sale.invoice_number}: {pi['reason']}",
                        performed_by=request.user,
                    )

            from apps.auditing.services import log_audit

            log_audit(
                user=request.user,
                action="PROCESS_RETURN",
                resource_type="Return",
                resource_id=return_record.pk,
                details={
                    "invoiceNumber": sale.invoice_number,
                    "totalRefund": return_record.total_refund,
                    "reason": overall_reason,
                },
                request=request,
            )

        return Response(
            {
                "success": True,
                "message": "Return processed successfully",
                "returnRecord": ReturnSerializer(return_record).data,
            },
            status=status.HTTP_201_CREATED,
        )
