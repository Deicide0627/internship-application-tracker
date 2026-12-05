import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from app import app


class TrackerTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        env = patch.dict(os.environ, {"TRACKER_DB": str(Path(directory.name) / "test.sqlite3")})
        env.start()
        self.addCleanup(env.stop)
        self.client = TestClient(app)
        self.addCleanup(self.client.close)

    def create(self, follow_up=None):
        return self.client.post("/api/applications", json={
            "company": "Example Labs", "role": "Developer Intern", "follow_up": follow_up,
        })

    def test_create_and_update(self):
        created = self.create()
        self.assertEqual(created.status_code, 201)
        identifier = created.json()["id"]
        self.assertEqual(self.client.patch(f"/api/applications/{identifier}",
                                          json={"status": "interview"}).status_code, 200)
        self.assertEqual(self.client.get("/api/applications").json()[0]["status"], "interview")

    def test_due_filter_excludes_closed_undated_and_future(self):
        due = self.create("2027-01-06").json()
        closed = self.create("2027-01-05").json()
        self.create()
        self.create("2027-01-07")
        self.client.patch(f"/api/applications/{closed['id']}", json={"status": "closed"})
        results = self.client.get("/api/applications", params={"due_by": "2027-01-06"}).json()
        self.assertEqual(results, [due])

    def test_rejects_invalid_input(self):
        self.assertEqual(self.create("2027-02-30").status_code, 422)
        self.assertEqual(self.client.patch("/api/applications/1", json={"status": "bad"}).status_code, 422)
        self.assertEqual(self.client.patch("/api/applications/1", json={"status": "offer"}).status_code, 404)

    def test_serves_interface(self):
        self.assertIn("Internship applications", self.client.get("/").text)

    def test_edit_and_clear_follow_up_preserves_status(self):
        row = self.create("2027-01-06").json()
        url = f"/api/applications/{row['id']}"
        self.client.patch(url, json={"status": "interview"})
        updated = self.client.patch(url, json={"follow_up": "2027-01-08"}).json()
        self.assertEqual((updated["status"], updated["follow_up"]), ("interview", "2027-01-08"))
        self.assertIsNone(self.client.patch(url, json={"follow_up": None}).json()["follow_up"])
        self.assertEqual(self.client.patch(url, json={}).status_code, 422)
