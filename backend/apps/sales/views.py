import math
import random
from django.db import transaction
from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsAuthenticatedAnyRole
from apps.inventory.services import allocate_stock_fefo, sync_medicine_quantity
from .models import Sale, SaleItem, SaleItemAllocation
from .serializers import SaleSerializer


class SaleListCreateView(APIView):
    permission_classes = [IsAuthenticatedAnyRole]

    def get(self, request):
        user = request.user
        start_date = request.query_params.get("startDate")
        end_date = request.query_params.get("endDate")
        customer_id = request.query_params.get("customerId")
        page = max(1, int(request.query_params.get("page", 1)))
        limit = max(1, min(100, int(request.query_params.get("limit", 50))))

        qs = (
            Sale.objects.all()
            .select_related("customer", "created_by")
            .prefetch_related(
                "items__medicine",
                "items__medicine__category",
                "items__batch_allocations",
            )
            .order_by("-created_at")
        )

        if user.role == "customer":
            qs = qs.filter(customer=user)
        elif customer_id:
            qs = qs.filter(customer_id=customer_id)

        if start_date:
            qs = qs.filter(created_at__gte=start_date)
        if end_date:
            qs = qs.filter(created_at__lte=f"{end_date} 23:59:59.999999")

        total = qs.count()
        skip = (page - 1) * limit
        sales = list(qs[skip : skip + limit])
        total_pages = math.ceil(total / limit) if total > 0 else 1

        return Response(
            {
                "success": True,
                "total": total,
                "page": page,
                "totalPages": total_pages,
                "count": len(sales),
                "sales": SaleSerializer(sales, many=True).data,
            },
            status=status.HTTP_200_OK,
        )

    def post(self, request):
        idempotency_key = request.headers.get("Idempotency-Key") or request.data.get("idempotencyKey")
        if idempotency_key:
            existing_sale = (
                Sale.objects.filter(idempotency_key=idempotency_key)
                .select_related("customer", "created_by")
                .prefetch_related("items__medicine", "items__batch_allocations")
                .first()
            )
            if existing_sale:
                return Response(
                    {
                        "success": True,
                        "message": "Duplicate request detected. Returning existing sale invoice.",
                        "isDuplicate": True,
                        "sale": SaleSerializer(existing_sale).data,
                    },
                    status=status.HTTP_200_OK,
                )

        items = request.data.get("items")
        payment_method = request.data.get("paymentMethod", "cash")
        discount = float(request.data.get("discount") or 0)
        customer_payload = request.data.get("customer")
        customer_info = request.data.get("customerInfo") or {}

        if not items or not isinstance(items, list) or len(items) == 0:
            return Response(
                {"success": False, "message": "At least one medicine item is required for a sale."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user = request.user
        customer_id = None
        if user.role == "customer":
            customer_id = user.pk
            customer_name = user.name
            customer_email = user.email
            customer_phone = user.phone
        elif customer_payload:
            customer_id = customer_payload
            customer_name = customer_info.get("name", "Customer")
            customer_email = customer_info.get("email", "")
            customer_phone = customer_info.get("phone", "")
        else:
            customer_name = customer_info.get("name", "Walk-in Customer")
            customer_email = customer_info.get("email", "")
            customer_phone = customer_info.get("phone", "")

        date_str = timezone.now().strftime("%Y%m%d")
        rand_suffix = random.randint(1000, 9999)
        invoice_number = f"INV-{date_str}-{rand_suffix}"

        with transaction.atomic():
            # 1. FEFO allocation
            allocated_items = allocate_stock_fefo(items)

            subtotal = sum(ai["subtotal"] for ai in allocated_items)
            tax_amount = sum((ai["subtotal"] * (ai["taxRate"] or 0)) / 100 for ai in allocated_items)
            total_amount = max(0.0, subtotal + tax_amount - discount)

            sale = Sale.objects.create(
                invoice_number=invoice_number,
                customer_id=customer_id,
                customer_name=customer_name,
                customer_email=customer_email,
                customer_phone=customer_phone,
                subtotal=round(subtotal, 2),
                tax_amount=round(tax_amount, 2),
                discount=round(discount, 2),
                total_amount=round(total_amount, 2),
                payment_method=payment_method,
                status="completed",
                idempotency_key=idempotency_key or None,
                created_by=user,
            )

            from apps.auditing.models import StockMovement

            for ai in allocated_items:
                sale_item = SaleItem.objects.create(
                    sale=sale,
                    medicine=ai["medicine"],
                    medicine_name=ai["medicineName"],
                    quantity=ai["quantity"],
                    unit_price=ai["unitPrice"],
                    tax_rate=ai["taxRate"],
                    subtotal=ai["subtotal"],
                )

                for alloc in ai["batchAllocations"]:
                    SaleItemAllocation.objects.create(
                        sale_item=sale_item,
                        batch=alloc["batch"],
                        batch_number=alloc["batchNumber"],
                        quantity=alloc["quantity"],
                        expiry_date=alloc["expiryDate"],
                        purchase_price=alloc["purchasePrice"],
                        selling_price=alloc["sellingPrice"],
                    )

                for touch in ai["touchedBatches"]:
                    batch = touch["batch"]
                    batch.save()

                    StockMovement.objects.create(
                        medicine=ai["medicine"],
                        batch=batch,
                        movement_type="SALE",
                        quantity=-touch["allocatedQty"],
                        balance_after=touch["balanceAfter"],
                        reference_type="Sale",
                        reference_id=str(sale.pk),
                        reason=f"Sale {invoice_number} (FEFO Allocation)",
                        performed_by=user,
                    )

                # Sync medicine quantity
                sync_medicine_quantity(ai["medicine"])
                ai["medicine"].quantity_sold += ai["quantity"]
                ai["medicine"].save(update_fields=["quantity_sold", "updated_at"])

            from apps.auditing.services import log_audit

            log_audit(
                user=user,
                action="PROCESS_SALE",
                resource_type="Sale",
                resource_id=sale.pk,
                details={
                    "invoiceNumber": sale.invoice_number,
                    "totalAmount": sale.total_amount,
                    "itemsCount": len(allocated_items),
                },
                request=request,
            )

        return Response(
            {
                "success": True,
                "message": "Sale processed successfully via FEFO allocation.",
                "sale": SaleSerializer(sale).data,
            },
            status=status.HTTP_201_CREATED,
        )


class SaleDetailView(APIView):
    permission_classes = [IsAuthenticatedAnyRole]

    def get(self, request, pk):
        sale = (
            Sale.objects.filter(pk=pk)
            .select_related("customer", "created_by")
            .prefetch_related(
                "items__medicine",
                "items__medicine__category",
                "items__batch_allocations",
            )
            .first()
        )
        if not sale:
            return Response(
                {"success": False, "message": "Sale record not found"},
                status=status.HTTP_404_NOT_FOUND,
            )

        if request.user.role == "customer" and sale.customer_id != request.user.pk:
            return Response(
                {"success": False, "message": "Forbidden: You do not have permission to view this sale."},
                status=status.HTTP_403_FORBIDDEN,
            )

        return Response({"success": True, "sale": SaleSerializer(sale).data}, status=status.HTTP_200_OK)


class SaleInvoiceView(APIView):
    permission_classes = [IsAuthenticatedAnyRole]

    def get(self, request, pk):
        sale = (
            Sale.objects.filter(pk=pk)
            .select_related("customer", "created_by")
            .prefetch_related("items__batch_allocations")
            .first()
        )
        if not sale:
            return Response(
                {"success": False, "message": "Invoice not found"},
                status=status.HTTP_404_NOT_FOUND,
            )

        if request.user.role == "customer" and sale.customer_id != request.user.pk:
            return Response(
                {"success": False, "message": "Forbidden: You do not have permission to view this invoice."},
                status=status.HTTP_403_FORBIDDEN,
            )

        invoice_data = {
            "pharmacy": {
                "name": "PharmaCare Pharmacy",
                "address": "123 Healthcare Boulevard, Medical District",
                "phone": "+1 (800) 555-CARE",
                "email": "support@pharmacare.local",
                "taxId": "TX-987654321",
            },
            "invoiceNumber": sale.invoice_number,
            "invoiceDate": sale.created_at,
            "customer": {
                "name": sale.customer_name,
                "email": sale.customer_email,
                "phone": sale.customer_phone,
            },
            "items": [
                {
                    "medicineName": it.medicine_name,
                    "quantity": it.quantity,
                    "unitPrice": it.unit_price,
                    "taxRate": it.tax_rate,
                    "subtotal": it.subtotal,
                    "batchAllocations": [
                        {
                            "batchNumber": ba.batch_number,
                            "quantity": ba.quantity,
                            "expiryDate": ba.expiry_date,
                        }
                        for ba in it.batch_allocations.all()
                    ],
                }
                for it in sale.items.all()
            ],
            "subtotal": sale.subtotal,
            "taxAmount": sale.tax_amount,
            "discount": sale.discount,
            "totalAmount": sale.total_amount,
            "paymentMethod": sale.payment_method,
            "billedBy": sale.created_by.name if sale.created_by else "Staff",
        }

        return Response({"success": True, "invoice": invoice_data}, status=status.HTTP_200_OK)
