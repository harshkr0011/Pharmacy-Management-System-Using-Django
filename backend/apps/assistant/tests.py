from unittest.mock import MagicMock, patch
from django.core.management import call_command
from django.utils import timezone
from rest_framework.test import APITestCase


class AssistantAndCalendarTests(APITestCase):
    def setUp(self):
        call_command("seed_pharma")
        self.admin_token = self._login("harsh@pharmacare.in", "Admin@123")
        self.staff_token = self._login("dheeraj@pharmacare.in", "Staff@123")
        self.customer_token = self._login("ashmit@pharmacare.in", "Customer@123")
        self.kirti_token = self._login("kirti@pharmacare.in", "Customer@123")

    def _login(self, email, password):
        res = self.client.post("/api/auth/login", {"email": email, "password": password})
        self.assertEqual(res.status_code, 200)
        return res.data["token"]

    def _auth(self, token):
        return {"HTTP_AUTHORIZATION": f"Bearer {token}"}

    def test_calendar_crud_and_role_isolation(self):
        today = timezone.localdate().isoformat()
        month = today[:7]

        # Customer creates personal refill reminder
        create_res = self.client.post(
            "/api/calendar/events",
            {
                "title": "Ashmit Vitamin Refill",
                "date": today,
                "time": "09:30",
                "eventType": "refill",
                "visibility": "team",  # Customer should be forced to personal
            },
            format="json",
            **self._auth(self.customer_token),
        )
        self.assertEqual(create_res.status_code, 201)
        event_id = create_res.data["event"]["id"]
        self.assertEqual(create_res.data["event"]["visibility"], "personal")

        # Another customer (Kirti) cannot see or delete Ashmit's event
        kirti_cal = self.client.get(f"/api/calendar/events?month={month}", **self._auth(self.kirti_token))
        self.assertEqual(kirti_cal.status_code, 200)
        self.assertFalse(any(e["id"] == event_id for e in kirti_cal.data["events"]))

        kirti_del = self.client.delete(f"/api/calendar/events/{event_id}", **self._auth(self.kirti_token))
        self.assertEqual(kirti_del.status_code, 403)

        # Staff (Dheeraj) sees batch expiry system events with medicine/batch stock metadata + can create team event
        staff_cal = self.client.get(f"/api/calendar/events?month={month}", **self._auth(self.staff_token))
        self.assertEqual(staff_cal.status_code, 200)
        expiry_events = [e for e in staff_cal.data["events"] if e["category"] == "expiry"]
        self.assertTrue(len(expiry_events) > 0)
        self.assertTrue(all(e.get("medicineId") and e.get("batchNumber") for e in expiry_events))

        team_res = self.client.post(
            "/api/calendar/events",
            {
                "title": "Stock Audit Shift",
                "date": today,
                "eventType": "audit",
                "visibility": "team",
            },
            format="json",
            **self._auth(self.staff_token),
        )
        self.assertEqual(team_res.status_code, 201)
        team_id = team_res.data["event"]["id"]

        admin_cal = self.client.get(f"/api/calendar/events?month={month}", **self._auth(self.admin_token))
        self.assertTrue(any(e["id"] == team_id for e in admin_cal.data["events"]))

        # Owner completes & deletes event
        patch_res = self.client.patch(
            f"/api/calendar/events/{event_id}",
            {"isCompleted": True},
            format="json",
            **self._auth(self.customer_token),
        )
        self.assertEqual(patch_res.status_code, 200)
        self.assertTrue(patch_res.data["event"]["isCompleted"])

        del_res = self.client.delete(f"/api/calendar/events/{event_id}", **self._auth(self.customer_token))
        self.assertEqual(del_res.status_code, 200)

    def test_chatbot_medicine_lookup_alerts_and_reminder_creation(self):
        # Unauthenticated blocked
        unauth = self.client.post("/api/assistant/chat", {"message": "hello"}, format="json")
        self.assertEqual(unauth.status_code, 401)

        # Customer medicine query returns Dolo 650mg card
        med_res = self.client.post(
            "/api/assistant/chat",
            {"message": "Check Dolo 650mg stock and price"},
            format="json",
            **self._auth(self.customer_token),
        )
        self.assertEqual(med_res.status_code, 200)
        self.assertTrue(any("Dolo 650mg" in c["name"] for c in med_res.data["cards"]))

        # Customer asking for expiry alerts gets polite RBAC restriction
        cust_alert = self.client.post(
            "/api/assistant/chat",
            {"message": "Show expiry alerts"},
            format="json",
            **self._auth(self.customer_token),
        )
        self.assertEqual(cust_alert.status_code, 200)
        self.assertIn("restricted", cust_alert.data["reply"].lower())

        # Admin asking for expiry alerts gets live counts
        admin_alert = self.client.post(
            "/api/assistant/chat",
            {"message": "Show expiry alerts"},
            format="json",
            **self._auth(self.admin_token),
        )
        self.assertEqual(admin_alert.status_code, 200)
        self.assertIn("Expired batches", admin_alert.data["reply"])

        # Chatbot reminder creation persists to CalendarEvent
        rem_res = self.client.post(
            "/api/assistant/chat",
            {"message": "Remind me tomorrow to refill Zincovit"},
            format="json",
            **self._auth(self.kirti_token),
        )
        self.assertEqual(rem_res.status_code, 200)
        self.assertIsNotNone(rem_res.data.get("actionPerformed"))
        self.assertEqual(rem_res.data["actionPerformed"]["type"], "calendar_event_created")

    @patch("apps.assistant.services.requests.post")
    def test_chatbot_falls_back_to_external_api_when_native_cannot_answer(self, mock_post):
        mock_resp = MagicMock()
        mock_resp.ok = True
        mock_resp.json.return_value = {
            "candidates": [{"content": {"parts": [{"text": "Ibuprofen can interact with blood thinners; consult a doctor."}]}}]
        }
        mock_post.return_value = mock_resp

        with self.settings():
            with patch.dict("os.environ", {"GEMINI_API_KEY": "test-key"}):
                # 1. Native CAN answer Dolo 650mg -> must stay local without hitting external API
                native_res = self.client.post(
                    "/api/assistant/chat",
                    {"message": "Check Dolo 650mg stock"},
                    format="json",
                    **self._auth(self.customer_token),
                )
                self.assertEqual(native_res.status_code, 200)
                self.assertEqual(native_res.data["provider"], "PharmaCare Local AI")
                mock_post.assert_not_called()

                # 2. Native CANNOT answer general medical question -> falls back to external API
                ext_res = self.client.post(
                    "/api/assistant/chat",
                    {"message": "What is the mechanism of action of warfarin?"},
                    format="json",
                    **self._auth(self.customer_token),
                )
                self.assertEqual(ext_res.status_code, 200)
                self.assertEqual(ext_res.data["provider"], "External API (Gemini)")
                self.assertIn("consult a doctor", ext_res.data["reply"])
                mock_post.assert_called_once()

    @patch("apps.assistant.services.requests.get")
    def test_chatbot_falls_back_to_public_openfda_without_llm_key(self, mock_get):
        mock_resp = MagicMock()
        mock_resp.ok = True
        mock_resp.json.return_value = {
            "results": [
                {
                    "openfda": {"brand_name": ["COUMADIN"]},
                    "indications_and_usage": ["Prophylaxis and treatment of venous thrombosis."],
                    "warnings": ["Major bleeding risk; monitor INR closely."],
                }
            ]
        }
        mock_get.return_value = mock_resp

        with patch.dict("os.environ", {"GEMINI_API_KEY": "", "OPENAI_API_KEY": "", "GROQ_API_KEY": ""}):
            res = self.client.post(
                "/api/assistant/chat",
                {"message": "Tell me about warfarin indications"},
                format="json",
                **self._auth(self.customer_token),
            )
            self.assertEqual(res.status_code, 200)
            self.assertEqual(res.data["provider"], "External API (OpenFDA)")
            self.assertIn("COUMADIN", res.data["reply"])
