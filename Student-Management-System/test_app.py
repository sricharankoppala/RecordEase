import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import app


class StudentTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "students.json"
        storage = patch.object(app, "DATA_FILE", self.path)
        storage.start()
        self.addCleanup(storage.stop)
        self.client = app.app.test_client()
        self.base = "/api/students"
        self.student = dict(roll_number="DEMO-01", name="Demo", year="2", branch="AIML",
                            email="student@example.org", cgpa="8.2", total_fees=10000,
                            fees_paid=6500, attendance=0, marks={"math": 0})
        self.url = self.base + "/DEMO-01"

    def test_dashboard(self):
        self.assertEqual(self.client.get("/").status_code, 200)

    def test_crud(self):
        self.assertEqual(self.client.get(self.base).json, [])
        self.assertEqual(self.client.post(self.base, json=self.student).status_code, 201)
        saved = self.client.put(self.url, json={"attendance": 100}).json["student"]
        self.assertEqual(saved["cgpa"], 8.2)
        self.assertEqual(saved["attendance"], 100)
        self.assertEqual(saved["marks"]["math"], 0)
        self.assertEqual(self.client.get(self.base).json, [saved])
        self.assertEqual(self.client.delete(self.url).status_code, 200)
        self.assertEqual(self.client.get(self.base).json, [])

    def test_duplicate_after_trimming(self):
        self.client.post(self.base, json=self.student)
        self.student["roll_number"] = " DEMO-01 "
        self.assertEqual(self.client.post(self.base, json=self.student).status_code, 400)

    def test_missing_records(self):
        self.assertEqual(self.client.delete(self.url).status_code, 404)
        self.assertEqual(self.client.put(self.url, json={"cgpa": 6}).status_code, 404)

    def test_bad_create(self):
        for data in ([], {}, "demo", dict(self.student, roll_number=" "),
                     dict(self.student, name=None), dict(self.student, attendance=101)):
            with self.subTest(data=data):
                self.assertEqual(self.client.post(self.base, json=data).status_code, 400)
        self.assertFalse(self.path.exists())

    def test_bad_changes_preserve_original(self):
        self.client.post(self.base, json=self.student)
        before = self.path.read_bytes()
        for key, value in (("cgpa", 11), ("cgpa", None), ("fees_paid", -1),
                           ("total_fees", 500), ("fees_paid", "Infinity"),
                           ("marks", {"math": 101}), ("marks", []), ("roll_number", "B"),
                           ("attendance", True), ("attendance", "NaN")):
            with self.subTest(field=key, value=value):
                self.assertEqual(self.client.put(self.url, json={key: value}).status_code, 400)
                self.assertEqual(self.path.read_bytes(), before)

    def test_malformed_file(self):
        for content in ("[", "{}", "[null]"):
            self.path.write_text(content)
            self.assertEqual(self.client.post(self.base, json=self.student).status_code, 500)
            self.assertEqual(self.path.read_text(), content)

    def test_failed_replace_preserves_data(self):
        self.client.post(self.base, json=self.student)
        before = self.path.read_bytes()
        with patch("app.os.replace", side_effect=OSError):
            self.assertEqual(self.client.delete(self.url).status_code, 500)
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])
