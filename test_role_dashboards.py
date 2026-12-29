"""Role sign-in and dashboard tests using an isolated database."""
import os
import tempfile
import unittest
from pathlib import Path
from uuid import uuid4

TEMP = tempfile.TemporaryDirectory()
os.environ["TANSTAR_DB_PATH"] = str(Path(TEMP.name) / "roles.db")
os.environ["TANSTAR_UPLOAD_DIR"] = str(Path(TEMP.name) / "uploads")
os.environ["TANSTAR_SEED_EXAMPLES"] = "1"

from app import app


class RoleDashboardTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        self.email = uuid4().hex + "@example.com"

    def register(self):
        return self.client.post("/renter/register", data={
            "name": "Test Renter", "email": self.email,
            "password": "test-password", "confirm": "test-password",
        })

    def test_guest_and_renter_navigation(self):
        self.assertEqual(self.client.get("/renter/dashboard").status_code, 302)
        response = self.register()
        self.assertTrue(response.location.endswith("/renter/dashboard"))
        page = self.client.get(response.location).get_data(as_text=True)
        self.assertIn("Renter dashboard", page)
        self.assertIn("Saved searches & alerts", page)
        self.assertNotIn("+ List a room", page)
        self.assertEqual(self.client.get("/dashboard").status_code, 302)
        self.assertEqual(self.client.get("/api/requests").status_code, 302)
        self.assertEqual(self.client.get("/my-applications?email=other@example.com").status_code, 200)
        self.assertNotIn("other@example.com", self.client.get(
            "/my-applications?email=other@example.com").get_data(as_text=True))

    def test_switch_roles_and_logout(self):
        self.register()
        response = self.client.post("/landlord/login", data={
            "email": "demo@tanstarsafehousing.co.zw", "password": "demo1234",
        })
        self.assertTrue(response.location.endswith("/dashboard"))
        page = self.client.get("/dashboard").get_data(as_text=True)
        self.assertIn("Landlord dashboard", page)
        self.assertIn("Nearby renter requests", page)
        self.assertNotIn("Renter dashboard", page)
        self.assertEqual(self.client.get("/renter/dashboard").status_code, 302)
        self.client.post("/landlord/logout")
        response = self.client.post("/renter/login?next=//example.com", data={
            "email": self.email, "password": "test-password",
        })
        self.assertTrue(response.location.endswith("/renter/dashboard"))
        self.client.post("/renter/logout")
        self.assertEqual(self.client.get("/renter/dashboard").status_code, 302)

    def test_legacy_profile_does_not_authenticate(self):
        with self.client.session_transaction() as session:
            session["profile"] = {"email": "someone@example.com"}
        self.assertEqual(self.client.get("/renter/dashboard").status_code, 302)
        self.assertEqual(self.client.get("/my-applications").status_code, 302)

    def test_renter_activity_uses_signed_in_email(self):
        self.register()
        response = self.client.post("/request-a-room", data={
            "renter_name": "Someone else", "email": "other@example.com",
            "phone": "", "area_label": "Senga", "type": "Private room",
            "budget": "150", "move_in": "2027-03-01", "lat": "-19.45", "lng": "29.81",
        })
        self.assertEqual(response.status_code, 302)
        page = self.client.get("/renter/dashboard").get_data(as_text=True)
        self.assertIn("Senga", page)
        self.assertNotIn("other@example.com", page)
        response = self.client.post("/room/rm_gweru_ridgemont/apply", data={
            "name": "Someone else", "email": "other@example.com",
            "move_in": "2027-03-01", "message": "Interested",
        })
        self.assertEqual(response.status_code, 302)
        page = self.client.get("/renter/dashboard").get_data(as_text=True)
        self.assertIn("Room in Ridgemont", page)


if __name__ == "__main__":
    unittest.main()
