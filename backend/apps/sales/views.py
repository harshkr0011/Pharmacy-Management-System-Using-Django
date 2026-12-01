import math
import uuid
from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.accounts.permissions import IsAuthenticatedAnyRole
from apps.common.utils import parse_aware_datetime, parse_int_id, parse_pagination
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
        page, limit = parse_pagination(request.query_params)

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
            parsed_customer_id = parse_int_id(customer_id)
            if parsed_customer_id is None:
                return Response(
                    {"success": False, "message": "Invalid customerId filter."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            qs = qs.filter(customer_id=parsed_customer_id)

        if start_date:
            qs = qs.filter(created_at__gte=parse_aware_datetime(start_date, end_of_day=False, field_name="startDate"))
        if end_date:
            qs = qs.filter(created_at__lte=parse_aware_datetime(end_date, end_of_day=True, field_name="endDate"))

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
        user = request.user
        idempotency_key = request.headers.get("Idempotency-Key") or request.data.get("idempotencyKey")
        if idempotency_key:
            existing_sale = (
                Sale.objects.filter(idempotency_key=idempotency_key, created_by=user)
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
        raw_payment_method = request.data.get("paymentMethod", "cash")
        payment_method = raw_payment_method.strip().lower() if isinstance(raw_payment_method, str) else ""
        if payment_method not in dict(Sale.PAYMENT_CHOICES):
            return Response(
                {"success": False, "message": "Invalid paymentMethod. Expected cash, card, upi, or wallet."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            discount = float(request.data.get("discount") or 0)
        except (TypeError, ValueError):
            return Response(
                {"success": False, "message": "Discount must be a valid number."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if discount < 0:
            return Response(
                {"success": False, "message": "Discount cannot be negative."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        customer_payload = request.data.get("customer")
        raw_customer_info = request.data.get("customerInfo")
        customer_info = raw_customer_info if isinstance(raw_customer_info, dict) else {}

        if not items or not isinstance(items, list) or len(items) == 0:
            return Response(
                {"success": False, "message": "At least one medicine item is required for a sale."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        customer_id = None
        if user.role == "customer":
            customer_id = user.pk
            customer_name = user.name
            customer_email = user.email
            customer_phone = user.phone
            # Customers cannot override catalog prices or apply arbitrary discounts
            discount = 0.0
        elif customer_payload:
            customer_id = parse_int_id(customer_payload)
            if customer_id is None:
                return Response(
                    {"success": False, "message": "Invalid customer ID."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            target_customer = User.objects.filter(pk=customer_id).first()
            if not target_customer:
                return Response(
                    {"success": False, "message": "Customer user not found."},
                    status=status.HTTP_404_NOT_FOUND,
                )
            customer_name = customer_info.get("name") or target_customer.name
            customer_email = customer_info.get("email") or target_customer.email
            customer_phone = customer_info.get("phone") or target_customer.phone
        else:
            customer_name = customer_info.get("name", "Walk-in Customer")
            customer_email = customer_info.get("email", "")
            customer_phone = customer_info.get("phone", "")

        date_str = timezone.localtime().strftime("%Y%m%d")
        invoice_number = f"INV-{date_str}-{uuid.uuid4().hex[:6].upper()}"

        try:
            with transaction.atomic():
                if idempotency_key:
                    existing_sale = (
                        Sale.objects.select_for_update()
                        .filter(idempotency_key=idempotency_key, created_by=user)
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

                # 1. FEFO allocation
                allocated_items = allocate_stock_fefo(
                    items,
                    allow_price_override=(user.role in ("admin", "staff")),
                )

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

                saved_batches = set()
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
                        if batch.pk not in saved_batches:
                            batch.save()
                            saved_batches.add(batch.pk)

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
        except IntegrityError:
            if idempotency_key:
                existing_sale = (
                    Sale.objects.filter(idempotency_key=idempotency_key, created_by=user)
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
            return Response(
                {"success": False, "message": "Duplicate idempotency key or invoice conflict."},
                status=status.HTTP_409_CONFLICT,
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
