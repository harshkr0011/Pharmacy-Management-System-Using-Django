import uuid
from django.db import transaction
from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsAdminUserRole
from apps.catalog.models import Medicine
from apps.common.utils import parse_aware_datetime, parse_int_id
from apps.inventory.models import Batch
from apps.inventory.services import sync_medicine_quantity
from apps.suppliers.models import Supplier
from .models import Purchase, PurchaseItem
from .serializers import PurchaseSerializer


class PurchaseListCreateView(APIView):
    permission_classes = [IsAdminUserRole]

    def get(self, request):
        purchases = (
            Purchase.objects.all()
            .select_related("supplier", "created_by")
            .prefetch_related("items__medicine")
            .order_by("-purchase_date")
        )
        return Response(
            {
                "success": True,
                "count": purchases.count(),
                "purchases": PurchaseSerializer(purchases, many=True).data,
            },
            status=status.HTTP_200_OK,
        )

    def post(self, request):
        raw_supplier = request.data.get("supplier") or request.data.get("supplierId")
        items = request.data.get("items")
        try:
            tax_amount = float(request.data.get("taxAmount") or 0)
        except (TypeError, ValueError):
            return Response(
                {"success": False, "message": "taxAmount must be a valid number."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if tax_amount < 0:
            return Response(
                {"success": False, "message": "taxAmount cannot be negative."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        raw_notes = request.data.get("notes")
        notes = raw_notes.strip() if isinstance(raw_notes, str) else ""

        if not raw_supplier:
            return Response(
                {"success": False, "message": "Supplier is required for purchase orders."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not items or not isinstance(items, list) or len(items) == 0:
            return Response(
                {"success": False, "message": "At least one purchase item is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        supplier_id = parse_int_id(raw_supplier)
        if supplier_id is None:
            return Response(
                {"success": False, "message": "Valid supplier ID is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        supplier = Supplier.objects.filter(pk=supplier_id).first()
        if not supplier:
            return Response(
                {"success": False, "message": "Supplier not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        # Validate ALL items before any DB write so invalid items never leave partial batch mutations
        subtotal = 0.0
        validated_items = []
        for item in items:
            if not isinstance(item, dict):
                return Response(
                    {"success": False, "message": "Each purchase item must be an object."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            raw_medicine = item.get("medicine") or item.get("medicineId")
            medicine_id = parse_int_id(raw_medicine)
            raw_batch = item.get("batchNumber")
            batch_number = raw_batch.strip().upper() if isinstance(raw_batch, str) else ""

            try:
                quantity = int(item.get("quantity") or 0)
                purchase_price = float(item.get("purchasePrice") or 0)
            except (TypeError, ValueError):
                return Response(
                    {"success": False, "message": "quantity and purchasePrice must be valid numbers."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            expiry_date_str = item.get("expiryDate")
            selling_price = item.get("sellingPrice")

            if (
                medicine_id is None
                or not batch_number
                or quantity <= 0
                or purchase_price <= 0
                or not expiry_date_str
            ):
                return Response(
                    {
                        "success": False,
                        "message": "Each item requires valid medicine, batchNumber, quantity > 0, purchasePrice > 0, and expiryDate.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            expiry_dt = parse_aware_datetime(expiry_date_str, end_of_day=True, field_name="expiryDate")

            medicine = Medicine.objects.filter(pk=medicine_id).first()
            if not medicine:
                return Response(
                    {"success": False, "message": f"Medicine with ID {medicine_id} not found."},
                    status=status.HTTP_404_NOT_FOUND,
                )

            if selling_price is not None and selling_price != "":
                try:
                    final_selling_price = float(selling_price)
                except (TypeError, ValueError):
                    return Response(
                        {"success": False, "message": "sellingPrice must be a valid number."},
                        status=status.HTTP_400_BAD_REQUEST,
                    )
                if final_selling_price < 0:
                    return Response(
                        {"success": False, "message": "sellingPrice cannot be negative."},
                        status=status.HTTP_400_BAD_REQUEST,
                    )
            else:
                final_selling_price = float(medicine.price if medicine.price else purchase_price * 1.25)

            item_subtotal = quantity * purchase_price
            subtotal += item_subtotal

            validated_items.append(
                {
                    "medicine": medicine,
                    "batch_number": batch_number,
                    "quantity": quantity,
                    "purchase_price": purchase_price,
                    "selling_price": final_selling_price,
                    "expiry_date": expiry_dt,
                    "subtotal": item_subtotal,
                }
            )

        now = timezone.now()
        date_str = timezone.localtime(now).strftime("%Y%m%d")
        purchase_number = f"PO-{date_str}-{uuid.uuid4().hex[:6].upper()}"

        with transaction.atomic():
            processed_items = []
            movements_to_create = []
            synced_medicines = {}

            for item in validated_items:
                medicine = item["medicine"]
                batch_number = item["batch_number"]
                quantity = item["quantity"]
                purchase_price = item["purchase_price"]
                final_selling_price = item["selling_price"]
                expiry_dt = item["expiry_date"]
                batch_status = "expired" if expiry_dt <= now else "active"

                existing_batch = (
                    Batch.objects.select_for_update()
                    .filter(medicine=medicine, batch_number=batch_number)
                    .first()
                )
                if existing_batch:
                    batch = existing_batch
                    batch.quantity += quantity
                    batch.initial_quantity += quantity
                    batch.purchase_price = purchase_price
                    batch.selling_price = final_selling_price
                    batch.expiry_date = expiry_dt
                    batch.supplier = supplier
                    batch.status = "depleted" if batch.quantity == 0 else batch_status
                    batch.save()
                else:
                    batch = Batch.objects.create(
                        medicine=medicine,
                        batch_number=batch_number,
                        supplier=supplier,
                        quantity=quantity,
                        initial_quantity=quantity,
                        purchase_price=purchase_price,
                        selling_price=final_selling_price,
                        expiry_date=expiry_dt,
                        status=batch_status,
                    )

                synced_medicines[medicine.pk] = medicine
                processed_items.append(item)

                movements_to_create.append(
                    {
                        "medicine": medicine,
                        "batch": batch,
                        "movement_type": "PURCHASE",
                        "quantity": quantity,
                        "balance_after": batch.quantity,
                        "reference_type": "Purchase",
                        "reason": f"Purchase Order {purchase_number}",
                        "performed_by": request.user,
                    }
                )

            for med in synced_medicines.values():
                sync_medicine_quantity(med)

            total_amount = round(subtotal + tax_amount, 2)

            purchase = Purchase.objects.create(
                supplier=supplier,
                purchase_number=purchase_number,
                subtotal=round(subtotal, 2),
                tax_amount=round(tax_amount, 2),
                total_amount=total_amount,
                status="received",
                created_by=request.user,
                notes=notes,
            )

            for pi in processed_items:
                PurchaseItem.objects.create(
                    purchase=purchase,
                    medicine=pi["medicine"],
                    batch_number=pi["batch_number"],
                    quantity=pi["quantity"],
                    purchase_price=pi["purchase_price"],
                    selling_price=pi["selling_price"],
                    expiry_date=pi["expiry_date"],
                    subtotal=pi["subtotal"],
                )

            from apps.auditing.models import StockMovement

            for mov in movements_to_create:
                StockMovement.objects.create(
                    medicine=mov["medicine"],
                    batch=mov["batch"],
                    movement_type=mov["movement_type"],
                    quantity=mov["quantity"],
                    balance_after=mov["balance_after"],
                    reference_type=mov["reference_type"],
                    reference_id=str(purchase.pk),
                    reason=mov["reason"],
                    performed_by=mov["performed_by"],
                )

            from apps.auditing.services import log_audit

            log_audit(
                user=request.user,
                action="CREATE_PURCHASE",
                resource_type="Purchase",
                resource_id=purchase.pk,
                details={
                    "purchaseNumber": purchase.purchase_number,
                    "supplier": supplier.name,
                    "totalAmount": purchase.total_amount,
                    "itemsCount": len(processed_items),
                },
                request=request,
            )

        return Response(
            {
                "success": True,
                "message": "Purchase order created and stock received successfully",
                "purchase": PurchaseSerializer(purchase).data,
            },
            status=status.HTTP_201_CREATED,
        )


class PurchaseDetailView(APIView):
    permission_classes = [IsAdminUserRole]

    def get(self, request, pk):
        purchase = (
            Purchase.objects.filter(pk=pk)
            .select_related("supplier", "created_by")
            .prefetch_related("items__medicine")
            .first()
        )
        if not purchase:
            return Response(
                {"success": False, "message": "Purchase record not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        return Response(
            {"success": True, "purchase": PurchaseSerializer(purchase).data},
            status=status.HTTP_200_OK,
        )
