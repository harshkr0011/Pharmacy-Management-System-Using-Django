from collections import defaultdict
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsStaffOrAdmin
from apps.catalog.models import Medicine
from apps.common.utils import parse_int_id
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
        sale_id = request.data.get("saleId") or request.data.get("sale")
        items = request.data.get("items")
        raw_overall_reason = request.data.get("reason")
        overall_reason = raw_overall_reason.strip() if isinstance(raw_overall_reason, str) else ""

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

        parsed_sale_id = parse_int_id(sale_id)
        if parsed_sale_id is None:
            return Response(
                {"success": False, "message": "Invalid sale ID."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        valid_conditions = dict(ReturnItem.CONDITION_CHOICES)

        with transaction.atomic():
            sale = (
                Sale.objects.select_for_update()
                .filter(pk=parsed_sale_id)
                .prefetch_related("items__batch_allocations")
                .first()
            )
            if not sale:
                return Response(
                    {"success": False, "message": "Sale record not found."},
                    status=status.HTTP_404_NOT_FOUND,
                )

            # Map sold quantities per (medicine_id, batch_id) from FEFO allocations
            sold_alloc_qty = defaultdict(int)
            total_sold_units = 0
            for sale_item in sale.items.all():
                total_sold_units += sale_item.quantity
                for alloc in sale_item.batch_allocations.all():
                    sold_alloc_qty[(sale_item.medicine_id, alloc.batch_id)] += alloc.quantity

            prior_returned_qty = defaultdict(int)
            total_prior_returned_units = 0
            for row in (
                ReturnItem.objects.filter(return_record__sale=sale, return_record__status="completed")
                .values("medicine_id", "batch_id")
                .annotate(total=Sum("quantity"))
            ):
                qty = row["total"] or 0
                prior_returned_qty[(row["medicine_id"], row["batch_id"])] += qty
                total_prior_returned_units += qty

            now = timezone.now()
            total_refund = 0.0
            processed_items = []
            batch_cache = {}
            pending_return_qty = defaultdict(int)
            current_returned_units = 0

            for item in items:
                if not isinstance(item, dict):
                    return Response(
                        {"success": False, "message": "Each return item must be an object."},
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                medicine_id = item.get("medicineId") or item.get("medicine")
                batch_id = item.get("batchId") or item.get("batch")
                try:
                    quantity = int(item.get("quantity") or 0)
                    unit_refund = float(item.get("unitRefund") or 0)
                except (TypeError, ValueError):
                    return Response(
                        {"success": False, "message": "quantity and unitRefund must be valid numbers."},
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                raw_item_reason = item.get("reason")
                item_reason = raw_item_reason.strip() if isinstance(raw_item_reason, str) else ""
                raw_condition = item.get("condition")
                condition = raw_condition.strip().lower() if isinstance(raw_condition, str) and raw_condition.strip() else "sellable"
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

                if condition not in valid_conditions:
                    return Response(
                        {"success": False, "message": "Invalid condition. Expected sellable, damaged, or expired."},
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

                if unit_refund < 0:
                    return Response(
                        {"success": False, "message": "unitRefund cannot be negative."},
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                parsed_medicine_id = parse_int_id(medicine_id)
                parsed_batch_id = parse_int_id(batch_id)
                if parsed_medicine_id is None or parsed_batch_id is None:
                    return Response(
                        {"success": False, "message": "Invalid medicine or batch ID for return."},
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                medicine = Medicine.objects.filter(pk=parsed_medicine_id).first()
                if parsed_batch_id in batch_cache:
                    batch = batch_cache[parsed_batch_id]
                else:
                    batch = Batch.objects.select_for_update().filter(pk=parsed_batch_id).first()
                    if batch:
                        batch_cache[parsed_batch_id] = batch

                if not medicine or not batch:
                    return Response(
                        {"success": False, "message": "Invalid medicine or batch for return."},
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                pair = (parsed_medicine_id, parsed_batch_id)
                max_returnable = sold_alloc_qty.get(pair, 0) - prior_returned_qty.get(pair, 0) - pending_return_qty[pair]
                if sold_alloc_qty.get(pair, 0) == 0:
                    return Response(
                        {
                            "success": False,
                            "message": f"Medicine '{medicine.name}' (Batch {batch.batch_number}) was not part of invoice {sale.invoice_number}.",
                        },
                        status=status.HTTP_400_BAD_REQUEST,
                    )
                if quantity > max_returnable:
                    return Response(
                        {
                            "success": False,
                            "message": f"Return quantity ({quantity}) exceeds remaining returnable quantity ({max(0, max_returnable)}) for '{medicine.name}' batch {batch.batch_number}.",
                        },
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                should_restock = condition == "sellable" and restock
                if should_restock and batch.expiry_date <= now:
                    return Response(
                        {
                            "success": False,
                            "message": f"Cannot restock expired batch {batch.batch_number} into sellable inventory.",
                        },
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                pending_return_qty[pair] += quantity
                current_returned_units += quantity
                subtotal = quantity * unit_refund
                total_refund += subtotal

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

            synced_medicines = {}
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
                    if batch.quantity > 0 and batch.expiry_date > now:
                        batch.status = "active"
                    batch.save()

                    synced_medicines[pi["medicine"].pk] = pi["medicine"]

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

            for med in synced_medicines.values():
                sync_medicine_quantity(med)

            if total_prior_returned_units + current_returned_units >= total_sold_units and total_sold_units > 0:
                sale.status = "refunded"
            else:
                sale.status = "partially_refunded"
            sale.save(update_fields=["status", "updated_at"])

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
