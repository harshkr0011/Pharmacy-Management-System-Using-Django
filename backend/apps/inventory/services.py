from datetime import timedelta
from django.db.models import Sum
from django.utils import timezone
from apps.common.exceptions import DomainError
from apps.common.utils import oid
from apps.catalog.models import Medicine
from .models import Batch


def sync_medicine_quantity(medicine):
    total = (
        Batch.objects.filter(medicine=medicine, quantity__gt=0).aggregate(total=Sum("quantity"))[
            "total"
        ]
        or 0
    )
    medicine.quantity = total
    medicine.save(update_fields=["quantity", "updated_at"])
    return total


def get_inventory_alerts():
    now = timezone.now()
    d30 = now + timedelta(days=30)
    d60 = now + timedelta(days=60)
    d90 = now + timedelta(days=90)

    def serialize_batch(b):
        return {
            "_id": oid(b),
            "batchNumber": b.batch_number,
            "quantity": b.quantity,
            "expiryDate": b.expiry_date.isoformat(),
            "status": b.status,
            "medicine": {
                "_id": oid(b.medicine),
                "name": b.medicine.name,
                "genericName": b.medicine.generic_name,
                "sku": b.medicine.sku,
                "category": b.medicine.category.name if b.medicine.category_id else None,
                "categoryName": b.medicine.category_name,
            },
            "supplier": {"name": b.supplier.name} if b.supplier_id else None,
        }

    qs = Batch.objects.filter(quantity__gt=0).select_related("medicine", "supplier", "medicine__category")
    expired = list(qs.filter(expiry_date__lte=now).order_by("expiry_date"))
    critical = list(qs.filter(expiry_date__gt=now, expiry_date__lte=d30).order_by("expiry_date"))
    warning = list(qs.filter(expiry_date__gt=d30, expiry_date__lte=d60).order_by("expiry_date"))
    upcoming = list(qs.filter(expiry_date__gt=d60, expiry_date__lte=d90).order_by("expiry_date"))

    stock_map = {}
    for row in (
        Batch.objects.filter(quantity__gt=0, expiry_date__gt=now)
        .values("medicine_id")
        .annotate(totalAvailableStock=Sum("quantity"))
    ):
        stock_map[row["medicine_id"]] = {
            "totalAvailableStock": row["totalAvailableStock"] or 0,
            "batchCount": Batch.objects.filter(
                medicine_id=row["medicine_id"], quantity__gt=0, expiry_date__gt=now
            ).count(),
        }

    low_stock = []
    out_of_stock = []
    for med in Medicine.objects.filter(is_active=True, status="unarchived").select_related("category"):
        info = stock_map.get(med.pk, {"totalAvailableStock": 0, "batchCount": 0})
        current = info["totalAvailableStock"]
        threshold = med.reorder_level or 10
        payload = {
            "_id": oid(med),
            "name": med.name,
            "genericName": med.generic_name,
            "sku": med.sku,
            "category": med.category.name if med.category_id else med.category_name,
            "currentStock": current,
            "reorderLevel": threshold,
            "deficit": max(0, threshold - current),
            "status": "out_of_stock" if current == 0 else "low_stock",
        }
        if current == 0:
            out_of_stock.append(payload)
        elif current <= threshold:
            low_stock.append(payload)

    return {
        "expiryAlerts": {
            "expired": [serialize_batch(b) for b in expired],
            "critical": [serialize_batch(b) for b in critical],
            "warning": [serialize_batch(b) for b in warning],
            "upcoming": [serialize_batch(b) for b in upcoming],
        },
        "stockAlerts": {
            "lowStock": low_stock,
            "outOfStock": out_of_stock,
        },
        "summary": {
            "criticalCount": len(critical),
            "warningCount": len(warning),
            "expiredCount": len(expired),
            "lowStockCount": len(low_stock),
            "outOfStockCount": len(out_of_stock),
        },
    }


def allocate_stock_fefo(items):
    now = timezone.now()
    allocated_items = []

    for item in items:
        medicine_id = item.get("medicineId") or item.get("medicine")
        requested_qty = int(item.get("quantity") or 0)
        unit_price = item.get("unitPrice")
        tax_rate = item.get("taxRate", 5)

        if requested_qty <= 0:
            raise DomainError(f"Invalid requested quantity {requested_qty} for medicine.", 400)

        medicine = Medicine.objects.filter(pk=medicine_id).first()
        if not medicine:
            raise DomainError(f"Medicine with ID {medicine_id} not found.", 404)

        if not medicine.is_active or medicine.status == "archived":
            raise DomainError(f"Medicine '{medicine.name}' is inactive or archived.", 400)

        # Query eligible non-expired batches sorted by earliest expiry date first (FEFO)
        eligible_batches = list(
            Batch.objects.filter(medicine=medicine, quantity__gt=0, expiry_date__gt=now).order_by("expiry_date")
        )

        total_available = sum(b.quantity for b in eligible_batches)

        if total_available < requested_qty:
            expired_batches = list(
                Batch.objects.filter(medicine=medicine, quantity__gt=0, expiry_date__lte=now)
            )
            expired_qty = sum(b.quantity for b in expired_batches)
            msg = (
                f"Insufficient non-expired stock for '{medicine.name}'. "
                f"Requested: {requested_qty}, Available eligible: {total_available}."
            )
            if expired_qty > 0:
                msg += f" ({expired_qty} units in stock are expired and cannot be sold)."
            raise DomainError(msg, 400)

        remaining = requested_qty
        batch_allocations = []
        touched_batches = []

        for batch in eligible_batches:
            if remaining <= 0:
                break

            take_qty = min(batch.quantity, remaining)
            new_batch_qty = batch.quantity - take_qty

            if new_batch_qty < 0:
                raise DomainError(
                    f"Critical invariant violation: Batch {batch.batch_number} would become negative.",
                    400,
                )

            batch.quantity = new_batch_qty
            if batch.quantity == 0:
                batch.status = "depleted"

            batch_allocations.append(
                {
                    "batch": batch,
                    "batchNumber": batch.batch_number,
                    "quantity": take_qty,
                    "expiryDate": batch.expiry_date,
                    "purchasePrice": batch.purchase_price,
                    "sellingPrice": batch.selling_price or (unit_price if unit_price is not None else medicine.price),
                }
            )

            touched_batches.append(
                {
                    "batch": batch,
                    "allocatedQty": take_qty,
                    "balanceAfter": new_batch_qty,
                }
            )

            remaining -= take_qty

        final_unit_price = float(unit_price if unit_price is not None else medicine.price)
        final_tax_rate = float(medicine.tax_rate if medicine.tax_rate is not None else tax_rate)
        item_subtotal = requested_qty * final_unit_price

        allocated_items.append(
            {
                "medicine": medicine,
                "medicineName": medicine.name,
                "quantity": requested_qty,
                "unitPrice": final_unit_price,
                "taxRate": final_tax_rate,
                "subtotal": item_subtotal,
                "batchAllocations": batch_allocations,
                "touchedBatches": touched_batches,
            }
        )

    return allocated_items
