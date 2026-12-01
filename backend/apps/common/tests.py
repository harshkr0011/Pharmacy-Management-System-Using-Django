from django.utils import timezone
from rest_framework.test import APITestCase
from django.core.management import call_command

from apps.catalog.models import Category, Medicine
from apps.inventory.models import Batch
from apps.suppliers.models import Supplier
from apps.auditing.models import StockMovement, AuditLog


class PharmaCareAcceptanceTests(APITestCase):
    def setUp(self):
        call_command("seed_pharma")

        # Login admin
        res = self.client.post("/api/auth/login", {"email": "admin@pharmacare.com", "password": "Admin@123"})
        self.assertEqual(res.status_code, 200)
        self.admin_token = res.data["token"]

        # Login staff
        res = self.client.post("/api/auth/login", {"email": "staff@pharmacare.com", "password": "Staff@123"})
        self.assertEqual(res.status_code, 200)
        self.staff_token = res.data["token"]

        # Login customer
        res = self.client.post("/api/auth/login", {"email": "customer@pharmacare.com", "password": "Customer@123"})
        self.assertEqual(res.status_code, 200)
        self.customer_token = res.data["token"]

    def auth_header(self, token):
        return {"HTTP_AUTHORIZATION": f"Bearer {token}"}

    # =========================================================================
    # Test 1: Core FEFO Allocation - Deducts stock from correct batch
    # =========================================================================
    def test_T01_fefo_allocation(self):
        paracetamol = Medicine.objects.get(name="Paracetamol 500mg")
        batch1 = Batch.objects.get(medicine=paracetamol, batch_number="PARA-B001-CRIT")
        batch2 = Batch.objects.get(medicine=paracetamol, batch_number="PARA-B002-WARN")

        self.assertEqual(batch1.quantity, 20)
        self.assertEqual(batch2.quantity, 50)

        # Purchase 25 units: FEFO should consume 20 from batch1 and 5 from batch2
        res = self.client.post(
            "/api/sales",
            {"items": [{"medicineId": paracetamol.pk, "quantity": 25}], "paymentMethod": "cash"},
            format="json",
            **self.auth_header(self.staff_token),
        )
        self.assertEqual(res.status_code, 201)
        self.assertTrue(res.data["success"])

        batch1.refresh_from_db()
        batch2.refresh_from_db()

        self.assertEqual(batch1.quantity, 0)
        self.assertEqual(batch1.status, "depleted")
        self.assertEqual(batch2.quantity, 45)

    # =========================================================================
    # Test 2: Negative Validation - Expired batches cannot be sold
    # =========================================================================
    def test_T02_expired_batches_cannot_be_sold(self):
        amoxicillin = Medicine.objects.get(name="Amoxicillin 500mg")
        expired_batch = Batch.objects.get(medicine=amoxicillin, batch_number="AMOX-B999-EXPIRED")

        self.assertEqual(expired_batch.quantity, 15)
        self.assertTrue(expired_batch.expiry_date < timezone.now())

        # Healthy batch has 40 units. Requesting 45 units would dip into expired batch.
        res = self.client.post(
            "/api/sales",
            {"items": [{"medicineId": amoxicillin.pk, "quantity": 45}], "paymentMethod": "cash"},
            format="json",
            **self.auth_header(self.staff_token),
        )
        self.assertEqual(res.status_code, 400)
        self.assertFalse(res.data["success"])
        self.assertIn("Insufficient non-expired stock", res.data["message"])

        expired_batch.refresh_from_db()
        self.assertEqual(expired_batch.quantity, 15)

    # =========================================================================
    # Test 3: Core - Low-stock alert appears correctly
    # =========================================================================
    def test_T03_low_stock_alert(self):
        res = self.client.get("/api/inventory/alerts", **self.auth_header(self.staff_token))
        self.assertEqual(res.status_code, 200)
        self.assertTrue(res.data["success"])

        low_stock_items = res.data["stockAlerts"]["lowStock"]
        cetirizine_alert = next((m for m in low_stock_items if m["name"] == "Cetirizine 10mg"), None)

        self.assertIsNotNone(cetirizine_alert)
        self.assertEqual(cetirizine_alert["currentStock"], 5)
        self.assertEqual(cetirizine_alert["reorderLevel"], 10)
        self.assertEqual(cetirizine_alert["status"], "low_stock")

    # =========================================================================
    # Test 4: Core - Near-expiry alert appears correctly
    # =========================================================================
    def test_T04_near_expiry_alerts(self):
        res = self.client.get("/api/inventory/alerts", **self.auth_header(self.staff_token))
        self.assertEqual(res.status_code, 200)

        expired_list = res.data["expiryAlerts"]["expired"]
        self.assertTrue(any(b["batchNumber"] == "AMOX-B999-EXPIRED" for b in expired_list))

        warning_list = res.data["expiryAlerts"]["warning"]
        self.assertTrue(any(b["batchNumber"] == "PARA-B002-WARN" for b in warning_list))

    # =========================================================================
    # Test 5: Negative - Returns require an explicit reason
    # =========================================================================
    def test_T05_returns_require_mandatory_reason(self):
        paracetamol = Medicine.objects.get(name="Paracetamol 500mg")
        sale_res = self.client.post(
            "/api/sales",
            {"items": [{"medicineId": paracetamol.pk, "quantity": 1}], "paymentMethod": "cash"},
            format="json",
            **self.auth_header(self.staff_token),
        )
        self.assertEqual(sale_res.status_code, 201)
        sale = sale_res.data["sale"]

        # Attempt return without reason
        res = self.client.post(
            "/api/returns",
            {
                "saleId": sale["id"],
                "reason": "",  # Empty top-level reason!
                "items": [
                    {
                        "medicineId": paracetamol.pk,
                        "batchId": sale["items"][0]["batchAllocations"][0]["batch"],
                        "quantity": 1,
                        "unitRefund": 24.0,
                        "reason": "",
                    }
                ],
            },
            format="json",
            **self.auth_header(self.staff_token),
        )
        self.assertEqual(res.status_code, 400)
        self.assertFalse(res.data["success"])
        self.assertIn("reason is strictly mandatory", res.data["message"])

    # =========================================================================
    # Test 6: Core - Stock adjustments are recorded in Ledger & AuditLog
    # =========================================================================
    def test_T06_stock_adjustment_auditable(self):
        batch = Batch.objects.get(batch_number="PARA-B003-FRESH")
        initial_qty = batch.quantity

        res = self.client.post(
            "/api/inventory/adjust",
            {
                "batchId": batch.pk,
                "adjustmentType": "DAMAGE",
                "quantityChange": -5,
                "reason": "Water damaged packaging in storage warehouse shelf A2",
            },
            format="json",
            **self.auth_header(self.staff_token),
        )
        self.assertEqual(res.status_code, 200)
        self.assertTrue(res.data["success"])

        batch.refresh_from_db()
        self.assertEqual(batch.quantity, initial_qty - 5)

        movement = StockMovement.objects.filter(
            batch=batch, movement_type="ADJUSTMENT_DAMAGE"
        ).order_by("-created_at").first()
        self.assertIsNotNone(movement)
        self.assertEqual(movement.quantity, -5)
        self.assertIn("Water damaged packaging", movement.reason)

        audit = AuditLog.objects.filter(
            action="STOCK_ADJUSTMENT", resource_id=str(batch.pk)
        ).order_by("-created_at").first()
        self.assertIsNotNone(audit)
        self.assertIn("Water damaged packaging", audit.details.get("reason", ""))

    # =========================================================================
    # Test 7: Negative - Stock never becomes negative
    # =========================================================================
    def test_T07_stock_never_becomes_negative(self):
        cetirizine = Medicine.objects.get(name="Cetirizine 10mg")
        batch = Batch.objects.get(medicine=cetirizine)

        # Batch quantity is 5, attempting adjustment of -10
        res = self.client.post(
            "/api/inventory/adjust",
            {
                "batchId": batch.pk,
                "adjustmentType": "DAMAGE",
                "quantityChange": -10,
                "reason": "Attempting excessive deduction",
            },
            format="json",
            **self.auth_header(self.staff_token),
        )
        self.assertEqual(res.status_code, 400)
        self.assertIn("cannot become negative", res.data["message"])

        batch.refresh_from_db()
        self.assertEqual(batch.quantity, 5)

    # =========================================================================
    # Test 8: Core - Stock report reconciles movements
    # =========================================================================
    def test_T08_stock_reconciliation_report(self):
        res = self.client.get("/api/reports/stock", **self.auth_header(self.admin_token))
        self.assertEqual(res.status_code, 200)
        self.assertTrue(res.data["success"])
        reconciliation = res.data["reconciliation"]
        self.assertGreater(reconciliation["totalCurrentPhysicalStock"], 0)
        self.assertIn("movementBreakdown", reconciliation)

    # =========================================================================
    # Test 9: Security - RBAC protection
    # =========================================================================
    def test_T09_rbac_protection(self):
        # 1. Unauthenticated -> 401
        res = self.client.get("/api/purchases")
        self.assertEqual(res.status_code, 401)

        # 2. Customer token accessing Admin API -> 403 Forbidden
        res = self.client.get("/api/purchases", **self.auth_header(self.customer_token))
        self.assertEqual(res.status_code, 403)
        self.assertIn("Forbidden: Access denied", res.data["message"])

    # =========================================================================
    # Test 10: Reliability - Duplicate sale requests do not deduct stock twice
    # =========================================================================
    def test_T10_idempotency_prevents_duplicate_deduction(self):
        paracetamol = Medicine.objects.get(name="Paracetamol 500mg")
        batch = Batch.objects.get(medicine=paracetamol, batch_number="PARA-B001-CRIT")
        initial_qty = batch.quantity

        idempotency_key = f"TEST-IDEMPOTENCY-{timezone.now().timestamp()}"

        # Request 1: First attempt
        res1 = self.client.post(
            "/api/sales",
            {"items": [{"medicineId": paracetamol.pk, "quantity": 2}], "paymentMethod": "card"},
            format="json",
            HTTP_IDEMPOTENCY_KEY=idempotency_key,
            **self.auth_header(self.staff_token),
        )
        self.assertEqual(res1.status_code, 201)
        invoice1 = res1.data["sale"]["invoiceNumber"]

        batch.refresh_from_db()
        self.assertEqual(batch.quantity, initial_qty - 2)

        # Request 2: Replay of identical request with same idempotency key
        res2 = self.client.post(
            "/api/sales",
            {"items": [{"medicineId": paracetamol.pk, "quantity": 2}], "paymentMethod": "card"},
            format="json",
            HTTP_IDEMPOTENCY_KEY=idempotency_key,
            **self.auth_header(self.staff_token),
        )
        self.assertEqual(res2.status_code, 200)
        self.assertTrue(res2.data.get("isDuplicate"))
        self.assertEqual(res2.data["sale"]["invoiceNumber"], invoice1)

        # Verify stock was NOT deducted a second time
        batch.refresh_from_db()
        self.assertEqual(batch.quantity, initial_qty - 2)

    # =========================================================================
    # Test 11: Validation - Non-numeric / legacy ObjectId returns 400, not 500
    # =========================================================================
    def test_T11_invalid_non_numeric_medicine_id_returns_400(self):
        res = self.client.post(
            "/api/sales",
            {
                "items": [{"medicineId": "6af2cea56da6344d1831e9e7", "quantity": 1, "unitPrice": 24.0}],
                "paymentMethod": "upi",
            },
            format="json",
            **self.auth_header(self.customer_token),
        )
        self.assertEqual(res.status_code, 400)
        self.assertFalse(res.data["success"])
        self.assertIn("Invalid medicine ID", res.data["message"])

        cat_res = self.client.get("/api/medicines?category=6af2cea56da6344d1831e9e7")
        self.assertEqual(cat_res.status_code, 200)
        self.assertTrue(cat_res.data["success"])

    # =========================================================================
    # Test 12: Catalog - Category & MedicalUse persist on create/update
    # =========================================================================
    def test_T12_medicine_category_and_medical_use_saved(self):
        cats = list(Category.objects.all()[:2])
        self.assertEqual(len(cats), 2)

        create_res = self.client.post(
            "/api/medicines",
            {
                "name": "Test Cefixime 200mg",
                "genericName": "Cefixime",
                "category": cats[0].pk,
                "price": 120.0,
                "taxRate": 0,
                "reorderLevel": 0,
                "MedicalUse": "Bacterial Infections",
            },
            format="json",
            **self.auth_header(self.admin_token),
        )
        self.assertEqual(create_res.status_code, 201)
        med = create_res.data["medicine"]
        self.assertEqual(med["category"]["id"], cats[0].pk)
        self.assertEqual(med["categoryName"], cats[0].name)
        self.assertEqual(med["MedicalUse"], "Bacterial Infections")
        self.assertEqual(med["taxRate"], 0.0)
        self.assertEqual(med["reorderLevel"], 0)

        # Update category via categoryId
        update_res = self.client.put(
            f"/api/medicines/{med['id']}",
            {"categoryId": cats[1].pk, "MedicalUse": "Updated Indication"},
            format="json",
            **self.auth_header(self.admin_token),
        )
        self.assertEqual(update_res.status_code, 200)
        updated = update_res.data["medicine"]
        self.assertEqual(updated["category"]["id"], cats[1].pk)
        self.assertEqual(updated["categoryName"], cats[1].name)
        self.assertEqual(updated["MedicalUse"], "Updated Indication")

        # Non-existent categoryId returns 400, not 500
        bad_cat = self.client.post(
            "/api/medicines",
            {"name": "Bad Cat Med", "price": 10, "categoryId": 999999},
            format="json",
            **self.auth_header(self.admin_token),
        )
        self.assertEqual(bad_cat.status_code, 400)

    # =========================================================================
    # Test 13: Security - Customer cannot tamper unitPrice or discount
    # =========================================================================
    def test_T13_customer_cannot_tamper_price_or_discount(self):
        paracetamol = Medicine.objects.get(name="Paracetamol 500mg")
        res = self.client.post(
            "/api/sales",
            {
                "items": [{"medicineId": paracetamol.pk, "quantity": 2, "unitPrice": 0}],
                "discount": 9999,
                "paymentMethod": "upi",
            },
            format="json",
            **self.auth_header(self.customer_token),
        )
        self.assertEqual(res.status_code, 201)
        sale = res.data["sale"]
        expected_subtotal = round(paracetamol.price * 2, 2)
        self.assertEqual(sale["subtotal"], expected_subtotal)
        self.assertEqual(sale["discount"], 0.0)
        self.assertGreater(sale["totalAmount"], 0)

    # =========================================================================
    # Test 14: FEFO - Duplicate medicineId lines deduct cumulatively
    # =========================================================================
    def test_T14_duplicate_medicine_items_deduct_cumulatively(self):
        paracetamol = Medicine.objects.get(name="Paracetamol 500mg")
        batch1 = Batch.objects.get(medicine=paracetamol, batch_number="PARA-B001-CRIT")
        initial_b1 = batch1.quantity  # 20

        res = self.client.post(
            "/api/sales",
            {
                "items": [
                    {"medicineId": paracetamol.pk, "quantity": 5},
                    {"medicineId": paracetamol.pk, "quantity": 7},
                ],
                "paymentMethod": "cash",
            },
            format="json",
            **self.auth_header(self.staff_token),
        )
        self.assertEqual(res.status_code, 201)
        batch1.refresh_from_db()
        self.assertEqual(batch1.quantity, initial_b1 - 12)

    # =========================================================================
    # Test 15: Purchases - Validation fails atomically before any batch write
    # =========================================================================
    def test_T15_purchase_validation_is_atomic(self):
        supplier = Supplier.objects.first()
        paracetamol = Medicine.objects.get(name="Paracetamol 500mg")
        before_qty = paracetamol.quantity

        res = self.client.post(
            "/api/purchases",
            {
                "supplierId": supplier.pk,
                "items": [
                    {
                        "medicine": paracetamol.pk,
                        "batchNumber": "ATOMIC-TEST-1",
                        "quantity": 10,
                        "purchasePrice": 5.0,
                        "expiryDate": "2028-12-31",
                    },
                    {
                        "medicine": 999999,
                        "batchNumber": "ATOMIC-TEST-2",
                        "quantity": 5,
                        "purchasePrice": 5.0,
                        "expiryDate": "2028-12-31",
                    },
                ],
            },
            format="json",
            **self.auth_header(self.admin_token),
        )
        self.assertEqual(res.status_code, 404)
        self.assertFalse(Batch.objects.filter(batch_number="ATOMIC-TEST-1").exists())
        paracetamol.refresh_from_db()
        self.assertEqual(paracetamol.quantity, before_qty)

    # =========================================================================
    # Test 16: Returns - Validates sold qty, blocks expired restock, sets status
    # =========================================================================
    def test_T16_return_validation_and_sale_status(self):
        paracetamol = Medicine.objects.get(name="Paracetamol 500mg")
        sale_res = self.client.post(
            "/api/sales",
            {"items": [{"medicineId": paracetamol.pk, "quantity": 3}], "paymentMethod": "cash"},
            format="json",
            **self.auth_header(self.staff_token),
        )
        self.assertEqual(sale_res.status_code, 201)
        sale = sale_res.data["sale"]
        alloc = sale["items"][0]["batchAllocations"][0]

        # Exceeding sold quantity returns 400
        over_res = self.client.post(
            "/api/returns",
            {
                "saleId": sale["id"],
                "reason": "Too many units",
                "items": [
                    {
                        "medicineId": paracetamol.pk,
                        "batchId": alloc["batch"],
                        "quantity": 5,
                        "unitRefund": 24.0,
                        "reason": "Over-return attempt",
                    }
                ],
            },
            format="json",
            **self.auth_header(self.staff_token),
        )
        self.assertEqual(over_res.status_code, 400)

        # Partial return updates sale status to partially_refunded
        ok_res = self.client.post(
            "/api/returns",
            {
                "saleId": sale["id"],
                "reason": "Customer returned 1 strip",
                "items": [
                    {
                        "medicineId": paracetamol.pk,
                        "batchId": alloc["batch"],
                        "quantity": 1,
                        "unitRefund": 24.0,
                        "reason": "Unopened strip",
                        "condition": "sellable",
                        "restock": True,
                    }
                ],
            },
            format="json",
            **self.auth_header(self.staff_token),
        )
        self.assertEqual(ok_res.status_code, 201)
        sale_detail = self.client.get(f"/api/sales/{sale['id']}", **self.auth_header(self.staff_token))
        self.assertEqual(sale_detail.data["sale"]["status"], "partially_refunded")

    # =========================================================================
    # Test 17: Validation - Invalid query/body types return 400, not 500
    # =========================================================================
    def test_T17_invalid_inputs_return_400_not_500(self):
        self.assertEqual(
            self.client.get("/api/reports/sales?days=abc", **self.auth_header(self.admin_token)).status_code,
            400,
        )
        self.assertEqual(
            self.client.get("/api/sales?startDate=not-a-date", **self.auth_header(self.admin_token)).status_code,
            400,
        )
        self.assertEqual(
            self.client.get("/api/medicines?page=xyz").status_code,
            400,
        )
        self.assertEqual(
            self.client.post("/api/auth/login", {"email": 123, "password": ["bad"]}, format="json").status_code,
            400,
        )
        batch = Batch.objects.get(batch_number="PARA-B003-FRESH")
        adj = self.client.post(
            "/api/inventory/adjust",
            {
                "batchId": batch.pk,
                "adjustmentType": "DAMAGE",
                "quantityChange": 5,
                "reason": "Positive damage should fail",
            },
            format="json",
            **self.auth_header(self.staff_token),
        )
        self.assertEqual(adj.status_code, 400)

    # =========================================================================
    # Test 18: Accounts - New staff can register, public admin register stays customer
    # =========================================================================
    def test_T18_staff_registration_allowed_and_admin_gated(self):
        staff_reg = self.client.post(
            "/api/auth/register",
            {
                "name": "New Pharmacist",
                "email": "newstaff@pharmacare.in",
                "password": "Password@123",
                "role": "staff",
            },
            format="json",
        )
        self.assertEqual(staff_reg.status_code, 201)
        self.assertEqual(staff_reg.data["user"]["role"], "staff")

        # Unauthenticated registration requesting admin must remain customer
        admin_attempt = self.client.post(
            "/api/auth/register",
            {
                "name": "Self Admin",
                "email": "selfadmin@pharmacare.in",
                "password": "Password@123",
                "role": "admin",
            },
            format="json",
        )
        self.assertEqual(admin_attempt.status_code, 201)
        self.assertEqual(admin_attempt.data["user"]["role"], "customer")

        # Authenticated admin CAN create another admin
        admin_create = self.client.post(
            "/api/auth/register",
            {
                "name": "Created Admin",
                "email": "createdadmin@pharmacare.in",
                "password": "Password@123",
                "role": "admin",
            },
            format="json",
            **self.auth_header(self.admin_token),
        )
        self.assertEqual(admin_create.status_code, 201)
        self.assertEqual(admin_create.data["user"]["role"], "admin")
