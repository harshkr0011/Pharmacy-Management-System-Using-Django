from django.utils import timezone
from rest_framework.test import APITestCase
from django.core.management import call_command

from apps.catalog.models import Medicine
from apps.inventory.models import Batch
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
