import random
from django.db import transaction
from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsAdminUserRole
from apps.catalog.models import Medicine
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
        supplier_id = request.data.get("supplier")
        items = request.data.get("items")
        tax_amount = float(request.data.get("taxAmount") or 0)
        notes = (request.data.get("notes") or "").strip()

        if not supplier_id:
            return Response(
                {"success": False, "message": "Supplier is required for purchase orders."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not items or not isinstance(items, list) or len(items) == 0:
            return Response(
                {"success": False, "message": "At least one purchase item is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        supplier = Supplier.objects.filter(pk=supplier_id).first()
        if not supplier:
            return Response(
                {"success": False, "message": "Supplier not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        date_str = timezone.now().strftime("%Y%m%d")
        rand_num = random.randint(1000, 9999)
        purchase_number = f"PO-{date_str}-{rand_num}"

        with transaction.atomic():
            subtotal = 0
            processed_items = []
            batches_to_update = []
            movements_to_create = []

            for item in items:
                medicine_id = item.get("medicine") or item.get("medicineId")
                batch_number = (item.get("batchNumber") or "").strip().upper()
                quantity = int(item.get("quantity") or 0)
                purchase_price = float(item.get("purchasePrice") or 0)
                expiry_date_str = item.get("expiryDate")
                selling_price = item.get("sellingPrice")

                if (
                    not medicine_id
                    or not batch_number
                    or quantity <= 0
                    or purchase_price <= 0
                    or not expiry_date_str
                ):
                    return Response(
                        {
                            "success": False,
                            "message": "Each item requires medicine, batchNumber, valid quantity > 0, purchasePrice > 0, and expiryDate.",
                        },
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                medicine = Medicine.objects.filter(pk=medicine_id).first()
                if not medicine:
                    return Response(
                        {"success": False, "message": f"Medicine with ID {medicine_id} not found."},
                        status=status.HTTP_404_NOT_FOUND,
                    )

                item_subtotal = quantity * purchase_price
                subtotal += item_subtotal
                final_selling_price = float(
                    selling_price
                    if selling_price is not None
                    else (medicine.price if medicine.price else purchase_price * 1.25)
                )

                processed_items.append(
                    {
                        "medicine": medicine,
                        "batch_number": batch_number,
                        "quantity": quantity,
                        "purchase_price": purchase_price,
                        "selling_price": final_selling_price,
                        "expiry_date": expiry_date_str,
                        "subtotal": item_subtotal,
                    }
                )

                # Batch find or create
                batch, created = Batch.objects.get_or_create(
                    medicine=medicine,
                    batch_number=batch_number,
                    defaults={
                        "supplier": supplier,
                        "quantity": quantity,
                        "initial_quantity": quantity,
                        "purchase_price": purchase_price,
                        "selling_price": final_selling_price,
                        "expiry_date": expiry_date_str,
                        "status": "active",
                    },
                )

                if not created:
                    batch.quantity += quantity
                    batch.purchase_price = purchase_price
                    batch.selling_price = final_selling_price
                    batch.expiry_date = expiry_date_str
                    batch.supplier = supplier
                    if batch.quantity > 0:
                        batch.status = "active"
                    batch.save()
                else:
                    batch.save()

                sync_medicine_quantity(medicine)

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
