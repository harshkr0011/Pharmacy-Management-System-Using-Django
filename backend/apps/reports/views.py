from datetime import timedelta
from django.db.models import Count, F, Sum
from django.db.models.functions import TruncDate
from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsAdminUserRole, IsStaffOrAdmin
from apps.auditing.models import StockMovement
from apps.catalog.models import Medicine
from apps.inventory.models import Batch
from apps.inventory.services import get_inventory_alerts
from apps.returns.models import ReturnRecord
from apps.sales.models import Sale, SaleItem, SaleItemAllocation
from apps.suppliers.models import Supplier


class ReportDashboardView(APIView):
    permission_classes = [IsStaffOrAdmin]

    def get(self, request):
        now = timezone.now()
        today_start = timezone.localtime(now).replace(hour=0, minute=0, second=0, microsecond=0)

        total_medicines = Medicine.objects.filter(status="unarchived").count()
        total_suppliers = Supplier.objects.filter(is_active=True).count()

        today_sales_agg = Sale.objects.filter(
            created_at__gte=today_start,
            status__in=["completed", "partially_refunded"],
        ).aggregate(total=Sum("total_amount"), count=Count("id"))

        today_sales = today_sales_agg["total"] or 0
        today_orders_count = today_sales_agg["count"] or 0

        active_batches = Batch.objects.filter(quantity__gt=0, expiry_date__gt=now)
        total_stock_units = active_batches.aggregate(total=Sum("quantity"))["total"] or 0

        valuation_agg = active_batches.aggregate(
            total_purchase=Sum(F("quantity") * F("purchase_price")),
            total_selling=Sum(F("quantity") * F("selling_price")),
        )
        total_purchase_val = valuation_agg["total_purchase"] or 0
        total_selling_val = valuation_agg["total_selling"] or 0

        alerts = get_inventory_alerts()

        return Response(
            {
                "success": True,
                "stats": {
                    "totalMedicines": total_medicines,
                    "totalSuppliers": total_suppliers,
                    "todaySales": round(today_sales, 2),
                    "todayOrdersCount": today_orders_count,
                    "totalStockUnits": total_stock_units,
                    "totalInventoryCost": round(total_purchase_val, 2),
                    "totalInventoryRetailValue": round(total_selling_val, 2),
                    "projectedGrossProfit": round(total_selling_val - total_purchase_val, 2),
                    "alertsSummary": alerts["summary"],
                },
            },
            status=status.HTTP_200_OK,
        )


class ReportSalesView(APIView):
    permission_classes = [IsAdminUserRole]

    def get(self, request):
        try:
            days = int(request.query_params.get("days", 30))
        except (TypeError, ValueError):
            return Response(
                {"success": False, "message": "days must be a valid integer."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        days = max(1, min(3650, days))
        start_date = timezone.now() - timedelta(days=days)

        # 1. Daily time-series
        daily_rows = (
            Sale.objects.filter(
                created_at__gte=start_date,
                status__in=["completed", "partially_refunded"],
            )
            .annotate(date=TruncDate("created_at"))
            .values("date")
            .annotate(totalSales=Sum("total_amount"), ordersCount=Count("id"))
            .order_by("date")
        )

        time_series = [
            {
                "_id": row["date"].strftime("%Y-%m-%d"),
                "totalSales": round(row["totalSales"] or 0, 2),
                "ordersCount": row["ordersCount"],
            }
            for row in daily_rows
        ]

        # 2. Top medicines
        top_rows = (
            SaleItem.objects.filter(
                sale__created_at__gte=start_date,
                sale__status__in=["completed", "partially_refunded"],
            )
            .values("medicine_id", "medicine_name")
            .annotate(
                totalQuantity=Sum("quantity"),
                totalRevenue=Sum("subtotal"),
            )
            .order_by("-totalQuantity")[:10]
        )

        top_medicines = [
            {
                "_id": str(r["medicine_id"]),
                "medicineName": r["medicine_name"],
                "totalQuantity": r["totalQuantity"],
                "totalRevenue": round(r["totalRevenue"] or 0, 2),
            }
            for r in top_rows
        ]

        # 3. Profitability calculation based on net sales & batch allocation COGS
        sales_rev_agg = Sale.objects.filter(
            created_at__gte=start_date,
            status__in=["completed", "partially_refunded"],
        ).aggregate(
            sub=Sum("subtotal"),
            disc=Sum("discount"),
        )
        returns_agg = ReturnRecord.objects.filter(
            created_at__gte=start_date,
            status="completed",
        ).aggregate(ref=Sum("total_refund"))

        cost_agg = SaleItemAllocation.objects.filter(
            sale_item__sale__created_at__gte=start_date,
            sale_item__sale__status__in=["completed", "partially_refunded"],
        ).aggregate(
            total_cost=Sum(F("quantity") * F("purchase_price")),
        )

        rev = max(0.0, (sales_rev_agg["sub"] or 0) - (sales_rev_agg["disc"] or 0) - (returns_agg["ref"] or 0))
        cost = cost_agg["total_cost"] or 0
        gross_profit = rev - cost
        profit_margin = (gross_profit / rev * 100) if rev > 0 else 0

        return Response(
            {
                "success": True,
                "timeSeries": time_series,
                "topMedicines": top_medicines,
                "profitability": {
                    "totalRevenue": round(rev, 2),
                    "totalCostOfGoodsSold": round(cost, 2),
                    "grossProfit": round(gross_profit, 2),
                    "profitMarginPercentage": round(profit_margin, 1),
                },
            },
            status=status.HTTP_200_OK,
        )


class ReportStockView(APIView):
    permission_classes = [IsAdminUserRole]

    def get(self, request):
        movements_agg = (
            StockMovement.objects.values("movement_type")
            .annotate(totalQuantity=Sum("quantity"), count=Count("id"))
        )

        movement_summary = {
            m["movement_type"]: {
                "totalQuantity": m["totalQuantity"],
                "transactionsCount": m["count"],
            }
            for m in movements_agg
        }

        total_current_stock = (
            Batch.objects.aggregate(total=Sum("quantity"))["total"] or 0
        )

        return Response(
            {
                "success": True,
                "reconciliation": {
                    "totalCurrentPhysicalStock": total_current_stock,
                    "movementBreakdown": movement_summary,
                },
            },
            status=status.HTTP_200_OK,
        )


class ReportExpiryView(APIView):
    permission_classes = [IsStaffOrAdmin]

    def get(self, request):
        alerts = get_inventory_alerts()
        return Response({"success": True, **alerts}, status=status.HTTP_200_OK)
