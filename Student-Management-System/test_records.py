"""Run with python -m unittest -v. Each test uses a disposable database."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from app import create_app
from main import main
from records import InvalidRecord, Records

SAMPLE = dict(roll_number="CS-01", name="Sample Student", branch="CSE", year="2",
              email="demo@example.org", cgpa=8.2, total_fees="20000", fees_paid="19500.25",
              marks={"math": 0, "science": 95})
API = "/api/students"
URL = API + "/CS-01"


class RecordTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "students.sqlite3"
        self.store = Records(self.path, seed=None)
        app = create_app(self.store)
        app.testing = True
        self.client = app.test_client()

    def test_dashboard(self):
        self.assertIn(b"RecordEase", self.client.get("/").data)
        for path in ["/static/js/app.js", "/static/css/styles.css"]:
            with self.client.get(path) as response:
                self.assertEqual(response.status_code, 200)

    def test_crud(self):
        response = self.client.post(API, json=SAMPLE)
        self.assertEqual(response.status_code, 201)
        first = response.json["student"]
        self.assertEqual(first["fees_paid"], 19500.25)
        self.assertIsNone(first["attendance"])
        self.assertEqual(self.client.get(URL).json, first)
        self.assertEqual(self.client.get(API).json, [first])
        response = self.client.put(URL, json={"attendance": 0, "version": first["version"]})
        self.assertEqual(response.status_code, 200)
        student = response.json["student"]
        self.assertEqual(student["attendance"], 0)
        self.assertEqual(student["marks"], SAMPLE["marks"])
        self.assertEqual(self.client.delete(URL).status_code, 200)
        self.assertEqual(self.client.get(API).json, [])
        with self.store.connection() as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM marks").fetchone()[0], 0)

    def test_duplicate_roll(self):
        self.store.add(SAMPLE)
        response = self.client.post(API, json={**SAMPLE, "roll_number": " cs-01 "})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(len(self.store.list_all()), 1)

    def test_invalid_update_leaves_original_intact(self):
        original = self.store.add(SAMPLE)
        for changes in [
            {"name": " "}, {"year": "2.5"}, {"email": "invalid"}, {"roll_number": "changed"},
            {"cgpa": 10.1}, {"cgpa": -1}, {"cgpa": None}, {"cgpa": "NaN"},
            {"attendance": 101}, {"attendance": True}, {"marks": []},
            {"marks": {"math": -1}}, {"marks": {"english": 101}},
            {"total_fees": 10}, {"fees_paid": -1}, {"fees_paid": "1.234"},
            {"fees_paid": "Infinity"}, {"fees_paid": 20001},
        ]:
            with self.subTest(changes=changes):
                self.assertEqual(self.client.put(URL, json=changes).status_code, 400)
                self.assertEqual(self.store.get("CS-01"), original)

    def test_missing_record(self):
        self.assertEqual(self.client.get(URL).status_code, 404)
        self.assertEqual(self.client.put(URL, json={}).status_code, 404)
        self.assertEqual(self.client.delete(URL).status_code, 404)

    def test_bad_payload(self):
        for body in ["{}", "[]", "null", "{"]:
            response = self.client.post(API, data=body, content_type="application/json")
            self.assertEqual(response.status_code, 400)
            self.assertIn("error", response.json)

    def test_dashboard_and_cli_edits_merge_only_for_untouched_fields(self):
        original = self.store.add(SAMPLE)
        with patch("main.Records", return_value=self.store), patch("builtins.input", side_effect=[
            "4", "CS-01", "CLI name", "", "", "", "", "6"
        ]):
            main()
        baseline = {"original": original, "version": original["version"]}
        response = self.client.put(URL, json={**baseline, "attendance": 95})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["student"]["name"], "CLI name")
        self.assertEqual(response.json["student"]["attendance"], 95)
        self.assertEqual(self.client.put(URL, json={**baseline, "name": "Stale name"}).status_code, 409)
        self.store.delete("CS-01")
        self.store.add(SAMPLE)
        self.assertEqual(self.client.put(URL, json={**baseline, "attendance": 80}).status_code, 409)

    def test_stale_edits_and_deletes(self):
        old = self.store.add(SAMPLE)
        other = Records(self.path, seed=None)
        updated = other.update("CS-01", {"cgpa": 9})
        response = self.client.put(URL, json={**old, "name": "Another name"})
        self.assertEqual(response.status_code, 409)
        result = self.client.delete(URL, query_string={"version": old["version"]})
        self.assertEqual(result.status_code, 409)
        self.assertEqual(self.store.get("CS-01"), updated)

    def test_cli_and_web_share_database(self):
        self.store.add(SAMPLE)
        # Only the name changes. Blank fields keep their existing values.
        inputs = ["4", "CS-01", "Demo Name", "", "", "", "", "6"]
        with patch("main.Records", return_value=Records(self.path, seed=None)), \
                patch("builtins.input", side_effect=inputs), patch("builtins.print"):
            main()
        result = self.client.get(URL).json
        self.assertEqual(result["name"], "Demo Name")
        self.assertEqual(result["marks"], SAMPLE["marks"])

    def test_import_is_atomic_and_runs_once(self):
        path = self.path.with_name("migration.sqlite3")
        seed = self.path.with_name("students.json")
        seed.write_text(json.dumps([SAMPLE, SAMPLE]), encoding="utf-8")
        with self.assertRaises(InvalidRecord):
            Records(path, seed)
        before = json.dumps([SAMPLE])
        seed.write_text(before, encoding="utf-8")
        db = Records(path, seed)
        self.assertEqual(db.get("CS-01")["marks"]["math"], 0)
        db.delete("CS-01")
        self.assertEqual(Records(path, seed).list_all(), [])
        self.assertEqual(seed.read_text(encoding="utf-8"), before)


if __name__ == "__main__":
    unittest.main()
