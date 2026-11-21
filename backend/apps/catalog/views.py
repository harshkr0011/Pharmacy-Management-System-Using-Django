import math
from django.db.models import Count, Min, Q, Sum
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsAdminUserRole, IsStaffOrAdmin
from .models import Category, Medicine
from .serializers import CategorySerializer, MedicineSerializer


class CategoryListCreateView(APIView):
    def get_permissions(self):
        if self.request.method == "POST":
            return [IsAdminUserRole()]
        return [AllowAny()]

    def get(self, request):
        categories = Category.objects.filter(is_active=True).order_by("name")
        return Response(
            {
                "success": True,
                "count": categories.count(),
                "categories": CategorySerializer(categories, many=True).data,
            },
            status=status.HTTP_200_OK,
        )

    def post(self, request):
        name = (request.data.get("name") or "").strip()
        if not name:
            return Response(
                {"success": False, "message": "Category name is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if Category.objects.filter(name__iexact=name).exists():
            return Response(
                {"success": False, "message": "Category with this name already exists."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        description = (request.data.get("description") or "").strip()
        category = Category.objects.create(name=name, description=description)

        try:
            from apps.auditing.services import log_audit
            log_audit(
                user=request.user,
                action="CREATE_CATEGORY",
                resource_type="Category",
                resource_id=category.pk,
                details={"name": category.name},
                request=request,
            )
        except Exception:
            pass

        return Response(
            {
                "success": True,
                "message": "Category created successfully",
                "category": CategorySerializer(category).data,
            },
            status=status.HTTP_201_CREATED,
        )


class CategoryDetailView(APIView):
    permission_classes = [IsAdminUserRole]

    def put(self, request, pk):
        category = Category.objects.filter(pk=pk).first()
        if not category:
            return Response(
                {"success": False, "message": "Category not found"},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = CategorySerializer(category, data=request.data, partial=True)
        if not serializer.is_valid():
            err_msg = "; ".join([f"{k}: {v[0]}" for k, v in serializer.errors.items()])
            return Response({"success": False, "message": err_msg}, status=status.HTTP_400_BAD_REQUEST)

        category = serializer.save()

        try:
            from apps.auditing.services import log_audit
            log_audit(
                user=request.user,
                action="UPDATE_CATEGORY",
                resource_type="Category",
                resource_id=category.pk,
                details={"name": category.name},
                request=request,
            )
        except Exception:
            pass

        return Response(
            {
                "success": True,
                "message": "Category updated successfully",
                "category": CategorySerializer(category).data,
            },
            status=status.HTTP_200_OK,
        )


class MedicineListView(APIView):
    def get_permissions(self):
        if self.request.method == "POST":
            return [IsAdminUserRole()]
        return [AllowAny()]

    def get(self, request):
        search = (request.query_params.get("search") or "").strip()
        category_id = request.query_params.get("category")
        status_filter = request.query_params.get("status", "unarchived")
        page = max(1, int(request.query_params.get("page", 1)))
        limit = max(1, min(100, int(request.query_params.get("limit", 50))))

        qs = Medicine.objects.all().select_related("category")

        if status_filter and status_filter != "all":
            qs = qs.filter(status=status_filter)

        if category_id:
            qs = qs.filter(Q(category_id=category_id) | Q(category__name=category_id))

        if search:
            qs = qs.filter(
                Q(name__icontains=search)
                | Q(generic_name__icontains=search)
                | Q(sku__icontains=search)
                | Q(barcode__icontains=search)
                | Q(medical_use__icontains=search)
                | Q(description__icontains=search)
            )

        total = qs.count()
        skip = (page - 1) * limit
        medicines = list(qs.order_by("name")[skip : skip + limit])

        # Batch aggregate eligible stock
        now = timezone.now()
        medicine_ids = [m.pk for m in medicines]

        from apps.inventory.models import Batch

        batch_aggs = (
            Batch.objects.filter(medicine_id__in=medicine_ids, quantity__gt=0, expiry_date__gt=now)
            .values("medicine_id")
            .annotate(
                eligible_stock=Sum("quantity"),
                batch_count=Count("id"),
                nearest_expiry=Min("expiry_date"),
            )
        )

        batch_map = {b["medicine_id"]: b for b in batch_aggs}

        for med in medicines:
            b_info = batch_map.get(med.pk, {})
            med.eligibleStock = b_info.get("eligible_stock") or 0
            med.batchCount = b_info.get("batch_count") or 0
            med.nearestExpiry = b_info.get("nearest_expiry")
            med.isLowStock = med.eligibleStock <= (med.reorder_level or 10)

        total_pages = math.ceil(total / limit) if total > 0 else 1

        return Response(
            {
                "success": True,
                "total": total,
                "page": page,
                "totalPages": total_pages,
                "count": len(medicines),
                "medicines": MedicineSerializer(medicines, many=True).data,
            },
            status=status.HTTP_200_OK,
        )

    def post(self, request):
        name = (request.data.get("name") or "").strip()
        price = request.data.get("price")

        if not name:
            return Response(
                {"success": False, "message": "Medicine name is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if price is None:
            return Response(
                {"success": False, "message": "Price is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if Medicine.objects.filter(name__iexact=name).exists():
            return Response(
                {"success": False, "message": "Medicine with this name already exists."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = MedicineSerializer(data=request.data)
        if not serializer.is_valid():
            err_msg = "; ".join([f"{k}: {v[0]}" for k, v in serializer.errors.items()])
            return Response({"success": False, "message": err_msg}, status=status.HTTP_400_BAD_REQUEST)

        medicine = serializer.save()

        try:
            from apps.auditing.services import log_audit
            log_audit(
                user=request.user,
                action="CREATE_MEDICINE",
                resource_type="Medicine",
                resource_id=medicine.pk,
                details={"name": medicine.name, "sku": medicine.sku},
                request=request,
            )
        except Exception:
            pass

        return Response(
            {
                "success": True,
                "message": "Medicine created successfully",
                "medicine": MedicineSerializer(medicine).data,
            },
            status=status.HTTP_201_CREATED,
        )


class MedicineDetailView(APIView):
    def get_permissions(self):
        if self.request.method == "DELETE":
            return [IsAdminUserRole()]
        elif self.request.method == "PUT":
            return [IsStaffOrAdmin()]
        return [AllowAny()]

    def get(self, request, pk):
        medicine = Medicine.objects.filter(pk=pk).select_related("category").first()
        if not medicine:
            return Response(
                {"success": False, "message": "Medicine not found"},
                status=status.HTTP_404_NOT_FOUND,
            )

        now = timezone.now()
        from apps.inventory.models import Batch
        from apps.inventory.serializers import BatchSerializer

        batches = Batch.objects.filter(medicine=medicine).select_related("supplier").order_by("expiry_date")
        eligible_stock = batches.filter(quantity__gt=0, expiry_date__gt=now).aggregate(total=Sum("quantity"))["total"] or 0

        medicine.eligibleStock = eligible_stock
        medicine.batchCount = batches.filter(quantity__gt=0, expiry_date__gt=now).count()
        medicine.nearestExpiry = batches.filter(quantity__gt=0, expiry_date__gt=now).values_list("expiry_date", flat=True).first()
        medicine.isLowStock = eligible_stock <= (medicine.reorder_level or 10)

        data = MedicineSerializer(medicine).data
        data["batches"] = BatchSerializer(batches, many=True).data

        return Response({"success": True, "medicine": data}, status=status.HTTP_200_OK)

    def put(self, request, pk):
        medicine = Medicine.objects.filter(pk=pk).first()
        if not medicine:
            return Response(
                {"success": False, "message": "Medicine not found"},
                status=status.HTTP_404_NOT_FOUND,
            )

        # Handle camelCase fields from frontend
        data = request.data.copy()
        if "genericName" in data:
            data["generic_name"] = data["genericName"]
        if "categoryName" in data:
            data["category_name"] = data["categoryName"]
        if "reorderLevel" in data:
            data["reorder_level"] = data["reorderLevel"]
        if "taxRate" in data:
            data["tax_rate"] = data["taxRate"]
        if "medicalUse" in data:
            data["medical_use"] = data["medicalUse"]
        if "activeIngredients" in data:
            data["active_ingredients"] = data["activeIngredients"]
        if "Status" in data:
            data["status"] = data["Status"]
        if "isActive" in data:
            data["is_active"] = data["isActive"]
        if "categoryId" in data:
            data["category_id"] = data["categoryId"]

        serializer = MedicineSerializer(medicine, data=data, partial=True)
        if not serializer.is_valid():
            err_msg = "; ".join([f"{k}: {v[0]}" for k, v in serializer.errors.items()])
            return Response({"success": False, "message": err_msg}, status=status.HTTP_400_BAD_REQUEST)

        medicine = serializer.save()

        try:
            from apps.auditing.services import log_audit
            log_audit(
                user=request.user,
                action="UPDATE_MEDICINE",
                resource_type="Medicine",
                resource_id=medicine.pk,
                details={"name": medicine.name},
                request=request,
            )
        except Exception:
            pass

        return Response(
            {
                "success": True,
                "message": "Medicine updated successfully",
                "medicine": MedicineSerializer(medicine).data,
            },
            status=status.HTTP_200_OK,
        )

    def delete(self, request, pk):
        medicine = Medicine.objects.filter(pk=pk).first()
        if not medicine:
            return Response(
                {"success": False, "message": "Medicine not found"},
                status=status.HTTP_404_NOT_FOUND,
            )

        medicine.status = "archived"
        medicine.save(update_fields=["status", "updated_at"])

        try:
            from apps.auditing.services import log_audit
            log_audit(
                user=request.user,
                action="ARCHIVE_MEDICINE",
                resource_type="Medicine",
                resource_id=medicine.pk,
                details={"name": medicine.name},
                request=request,
            )
        except Exception:
            pass

        return Response(
            {"success": True, "message": "Medicine archived successfully"},
            status=status.HTTP_200_OK,
        )
