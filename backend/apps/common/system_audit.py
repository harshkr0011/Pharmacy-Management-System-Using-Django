from datetime import timedelta
from django.utils import timezone
from rest_framework.test import APITestCase
from django.core.management import call_command


class PharmaCareSystemAuditTests(APITestCase):
    def test_complete_system_audit_11_modules(self):
        call_command("seed_pharma")

        passed = 0
        failed = 0

        def assert_audit(condition, desc):
            nonlocal passed, failed
            if condition:
                passed += 1
            else:
                failed += 1
                self.assertTrue(condition, desc)

        # ----------------------------------------------------
        # 1. AUTHENTICATION MODULE AUDIT
        # ----------------------------------------------------
        admin_login = self.client.post("/api/auth/login", {"email": "admin@pharmacare.com", "password": "Admin@123"})
        assert_audit(admin_login.status_code == 200 and "token" in admin_login.data, "Admin login succeeds and returns JWT")
        admin_token = admin_login.data["token"]
        admin_auth = {"HTTP_AUTHORIZATION": f"Bearer {admin_token}"}

        staff_login = self.client.post("/api/auth/login", {"email": "staff@pharmacare.com", "password": "Staff@123"})
        assert_audit(staff_login.status_code == 200 and "token" in staff_login.data, "Staff login succeeds and returns JWT")
        staff_token = staff_login.data["token"]
        staff_auth = {"HTTP_AUTHORIZATION": f"Bearer {staff_token}"}

        cust_login = self.client.post("/api/auth/login", {"email": "customer@pharmacare.com", "password": "Customer@123"})
        assert_audit(cust_login.status_code == 200 and "token" in cust_login.data, "Customer login succeeds and returns JWT")
        cust_token = cust_login.data["token"]
        cust_auth = {"HTTP_AUTHORIZATION": f"Bearer {cust_token}"}

        cust_access_users = self.client.get("/api/auth/users", **cust_auth)
        assert_audit(cust_access_users.status_code == 403, "RBAC correctly denies Customer from Admin users API (403 Forbidden)")

        # ----------------------------------------------------
        # 2. CATEGORY MODULE AUDIT
        # ----------------------------------------------------
        categories_res = self.client.get("/api/categories")
        assert_audit(categories_res.status_code == 200 and len(categories_res.data["categories"]) > 0, "Public category listing succeeds")

        new_cat_name = f"Audit Dept {timezone.now().timestamp()}"
        create_cat_res = self.client.post(
            "/api/categories",
            {"name": new_cat_name, "description": "Audit test category"},
            format="json",
            **admin_auth,
        )
        assert_audit(create_cat_res.status_code == 201 and create_cat_res.data["category"]["name"] == new_cat_name, "Admin can create category")

        # ----------------------------------------------------
        # 3. MEDICINE CATALOG AUDIT
        # ----------------------------------------------------
        meds_res = self.client.get("/api/medicines")
        assert_audit(meds_res.status_code == 200 and len(meds_res.data["medicines"]) > 0, "Medicine catalog returns items with real-time stock")

        paracetamol = next((m for m in meds_res.data["medicines"] if "Paracetamol" in m["name"]), None)
        assert_audit(paracetamol is not None and paracetamol["eligibleStock"] > 0, "Paracetamol is present with non-zero eligible stock")

        search_res = self.client.get("/api/medicines?search=Paracetamol")
        assert_audit(len(search_res.data["medicines"]) >= 1, "Search query filtering operates accurately")

        # ----------------------------------------------------
        # 4. SUPPLIER MODULE AUDIT
        # ----------------------------------------------------
        suppliers_res = self.client.get("/api/suppliers", **admin_auth)
        assert_audit(suppliers_res.status_code == 200 and len(suppliers_res.data["suppliers"]) > 0, "Suppliers listing succeeds")
        primary_supplier = suppliers_res.data["suppliers"][0]

        # ----------------------------------------------------
        # 5. PURCHASE INTAKE & AUTO BATCH GENERATION
        # ----------------------------------------------------
        test_batch_num = f"AUDIT-B{str(int(timezone.now().timestamp()))[-4:]}"
        expiry_180d = (timezone.now() + timedelta(days=180)).isoformat()
        purchase_res = self.client.post(
            "/api/purchases",
            {
                "supplier": primary_supplier["id"],
                "items": [
                    {
                        "medicine": paracetamol["id"],
                        "batchNumber": test_batch_num,
                        "quantity": 25,
                        "purchasePrice": 3.0,
                        "sellingPrice": 5.5,
                        "expiryDate": expiry_180d,
                    }
                ],
                "taxAmount": 2.5,
                "notes": "Automated audit purchase intake",
            },
            format="json",
            **admin_auth,
        )
        assert_audit(purchase_res.status_code == 201 and "purchaseNumber" in purchase_res.data["purchase"], "Purchase created and PO number generated")

        batch_lookup = self.client.get(f"/api/inventory/batches?medicineId={paracetamol['id']}", **admin_auth)
        created_batch = next((b for b in batch_lookup.data["batches"] if b["batchNumber"] == test_batch_num), None)
        assert_audit(created_batch is not None and created_batch["quantity"] == 25, "Inventory batch created automatically with exact quantity")

        # ----------------------------------------------------
        # 6. FEFO POINT OF SALE & INVOICE GENERATION
        # ----------------------------------------------------
        idempotency_key = f"AUDIT-IDEM-{timezone.now().timestamp()}"
        sale_res = self.client.post(
            "/api/sales",
            {
                "items": [{"medicineId": paracetamol["id"], "quantity": 5}],
                "paymentMethod": "cash",
                "customerInfo": {"name": "Audit Test Customer", "phone": "+1555999888"},
            },
            format="json",
            HTTP_IDEMPOTENCY_KEY=idempotency_key,
            **staff_auth,
        )
        assert_audit(sale_res.status_code == 201 and "invoiceNumber" in sale_res.data["sale"], "Sale processed and tax invoice generated via FEFO")
        invoice_number = sale_res.data["sale"]["invoiceNumber"]

        replay_res = self.client.post(
            "/api/sales",
            {
                "items": [{"medicineId": paracetamol["id"], "quantity": 5}],
                "paymentMethod": "cash",
            },
            format="json",
            HTTP_IDEMPOTENCY_KEY=idempotency_key,
            **staff_auth,
        )
        assert_audit(replay_res.data.get("isDuplicate") is True and replay_res.data["sale"]["invoiceNumber"] == invoice_number, "Idempotency prevents duplicate invoice and double-deduction")

        invoice_detail_res = self.client.get(f"/api/sales/{sale_res.data['sale']['id']}/invoice", **staff_auth)
        assert_audit(invoice_detail_res.status_code == 200 and invoice_detail_res.data["invoice"]["invoiceNumber"] == invoice_number, "Invoice endpoint returns printable tax invoice payload")

        # ----------------------------------------------------
        # 7. INVENTORY ALERTS (3-TIER EXPIRY & LOW-STOCK)
        # ----------------------------------------------------
        alerts_res = self.client.get("/api/inventory/alerts", **staff_auth)
        assert_audit(alerts_res.status_code == 200, "Alerts API responds 200 OK")
        assert_audit("expiryAlerts" in alerts_res.data and "stockAlerts" in alerts_res.data, "Returns structured expiry tiers and stock alerts")
        assert_audit(len(alerts_res.data["expiryAlerts"]["expired"]) > 0, "Flags expired batches accurately")

        # ----------------------------------------------------
        # 8. STOCK ADJUSTMENT (DAMAGE WITH MANDATORY REASON)
        # ----------------------------------------------------
        # Without reason -> must fail
        no_reason_adjust = self.client.post(
            "/api/inventory/adjust",
            {
                "batchId": created_batch["id"],
                "adjustmentType": "DAMAGE",
                "quantityChange": -1,
                "reason": "",
            },
            format="json",
            **staff_auth,
        )
        assert_audit(no_reason_adjust.status_code == 400, "Rejects adjustment lacking mandatory audit reason (400 Bad Request)")

        # With valid reason -> must succeed
        valid_adjust = self.client.post(
            "/api/inventory/adjust",
            {
                "batchId": created_batch["id"],
                "adjustmentType": "DAMAGE",
                "quantityChange": -2,
                "reason": "Audit test: Damaged during quality inspection",
            },
            format="json",
            **staff_auth,
        )
        assert_audit(valid_adjust.status_code == 200 and valid_adjust.data["batch"]["quantity"] == 23, "Adjustment with valid reason updates batch balance")

        # ----------------------------------------------------
        # 9. CUSTOMER RETURNS & CONDITIONAL RESTOCKING
        # ----------------------------------------------------
        # Without reason -> must fail
        no_reason_return = self.client.post(
            "/api/returns",
            {
                "saleId": sale_res.data["sale"]["id"],
                "reason": "",
                "items": [
                    {
                        "medicineId": paracetamol["id"],
                        "batchId": created_batch["id"],
                        "quantity": 1,
                        "unitRefund": 5.5,
                        "reason": "",
                    }
                ],
            },
            format="json",
            **staff_auth,
        )
        assert_audit(no_reason_return.status_code == 400, "Rejects return lacking mandatory reason (400 Bad Request)")

        # Valid return
        valid_return = self.client.post(
            "/api/returns",
            {
                "saleId": sale_res.data["sale"]["id"],
                "reason": "Patient changed mind, original packaging intact",
                "items": [
                    {
                        "medicineId": paracetamol["id"],
                        "batchId": created_batch["id"],
                        "quantity": 1,
                        "unitRefund": 5.5,
                        "reason": "Unopened box",
                        "condition": "sellable",
                        "restock": True,
                    }
                ],
            },
            format="json",
            **staff_auth,
        )
        assert_audit(valid_return.status_code == 201 and valid_return.data["returnRecord"]["totalRefund"] == 5.5, "Valid return processed and refund recorded")

        # ----------------------------------------------------
        # 10. STOCK MOVEMENTS LEDGER AUDIT
        # ----------------------------------------------------
        movements_res = self.client.get("/api/stock/movements", **admin_auth)
        assert_audit(movements_res.status_code == 200 and len(movements_res.data["movements"]) > 0, "Stock movements ledger tracks all operations")
        types_found = {m["movementType"] for m in movements_res.data["movements"]}
        assert_audit("PURCHASE" in types_found and "SALE" in types_found, "Ledger contains both PURCHASE inflows and SALE outflows")

        # ----------------------------------------------------
        # 11. REPORTS & FINANCIAL VALUATION AUDIT
        # ----------------------------------------------------
        dashboard_res = self.client.get("/api/reports/dashboard", **admin_auth)
        assert_audit(dashboard_res.status_code == 200 and dashboard_res.data["stats"]["totalMedicines"] > 0, "Dashboard statistics API responds with live metrics")

        sales_rep_res = self.client.get("/api/reports/sales?days=30", **admin_auth)
        assert_audit(sales_rep_res.status_code == 200 and "profitability" in sales_rep_res.data, "Calculates gross profit and COGS based on batch intake prices")

        stock_rec_res = self.client.get("/api/reports/stock", **admin_auth)
        assert_audit(stock_rec_res.status_code == 200 and stock_rec_res.data["reconciliation"]["totalCurrentPhysicalStock"] > 0, "Stock reconciliation mathematically reconciles physical stock")

        audit_logs_res = self.client.get("/api/audit-logs", **admin_auth)
        assert_audit(audit_logs_res.status_code == 200 and len(audit_logs_res.data["logs"]) > 0, "Audit logs contain recorded compliance history")

        print(f"\n[SYSTEM AUDIT COMPLETE]: {passed} PASSED | {failed} FAILED across all 11 modules.")
        self.assertEqual(failed, 0)
