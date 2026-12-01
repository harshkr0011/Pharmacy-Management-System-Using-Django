from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.accounts.permissions import IsAdminUserRole, IsStaffOrAdmin
from .models import Supplier
from .serializers import SupplierSerializer


class SupplierListCreateView(APIView):
    def get_permissions(self):
        if self.request.method == "POST":
            return [IsAdminUserRole()]
        return [IsStaffOrAdmin()]

    def get(self, request):
        suppliers = Supplier.objects.all().order_by("name")
        return Response(
            {
                "success": True,
                "count": suppliers.count(),
                "suppliers": SupplierSerializer(suppliers, many=True).data,
            },
            status=status.HTTP_200_OK,
        )

    def post(self, request):
        raw_name = request.data.get("name")
        name = raw_name.strip() if isinstance(raw_name, str) else ""
        if not name:
            return Response(
                {"success": False, "message": "Supplier name is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = SupplierSerializer(data=request.data)
        if not serializer.is_valid():
            err_msg = "; ".join([f"{k}: {v[0]}" for k, v in serializer.errors.items()])
            return Response({"success": False, "message": err_msg}, status=status.HTTP_400_BAD_REQUEST)

        supplier = serializer.save()

        try:
            from apps.auditing.services import log_audit
            log_audit(
                user=request.user,
                action="CREATE_SUPPLIER",
                resource_type="Supplier",
                resource_id=supplier.pk,
                details={"name": supplier.name},
                request=request,
            )
        except Exception:
            pass

        return Response(
            {
                "success": True,
                "message": "Supplier created successfully",
                "supplier": SupplierSerializer(supplier).data,
            },
            status=status.HTTP_201_CREATED,
        )


class SupplierDetailView(APIView):
    permission_classes = [IsAdminUserRole]

    def put(self, request, pk):
        supplier = Supplier.objects.filter(pk=pk).first()
        if not supplier:
            return Response(
                {"success": False, "message": "Supplier not found"},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = SupplierSerializer(supplier, data=request.data, partial=True)
        if not serializer.is_valid():
            err_msg = "; ".join([f"{k}: {v[0]}" for k, v in serializer.errors.items()])
            return Response({"success": False, "message": err_msg}, status=status.HTTP_400_BAD_REQUEST)

        supplier = serializer.save()

        try:
            from apps.auditing.services import log_audit
            log_audit(
                user=request.user,
                action="UPDATE_SUPPLIER",
                resource_type="Supplier",
                resource_id=supplier.pk,
                details={"name": supplier.name},
                request=request,
            )
        except Exception:
            pass

        return Response(
            {
                "success": True,
                "message": "Supplier updated successfully",
                "supplier": SupplierSerializer(supplier).data,
            },
            status=status.HTTP_200_OK,
        )


class SupplierPurchasesView(APIView):
    permission_classes = [IsAdminUserRole]

    def get(self, request, pk):
        from apps.purchases.models import Purchase
        from apps.purchases.serializers import PurchaseSerializer

        purchases = Purchase.objects.filter(supplier_id=pk).select_related("supplier", "created_by").prefetch_related("items__medicine").order_by("-purchase_date")
        return Response(
            {
                "success": True,
                "count": purchases.count(),
                "purchases": PurchaseSerializer(purchases, many=True).data,
            },
            status=status.HTTP_200_OK,
        )
