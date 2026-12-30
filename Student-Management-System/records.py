"""Shared storage and validation for the terminal and the web dashboard."""
import json
import math
import os
import re
import sqlite3
from contextlib import closing, contextmanager
from decimal import Decimal, InvalidOperation
from pathlib import Path
from uuid import uuid4

HERE = Path(__file__).resolve().parent
DEFAULT_DB = HERE / "recordease.sqlite3"
DEFAULT_SEED = HERE / "students.json"


class InvalidRecord(ValueError):
    status = 400


class MissingRecord(InvalidRecord):
    status = 404


class Conflict(InvalidRecord):
    status = 409


def text(value, field, limit=100):
    if not isinstance(value, str) or not value.strip() or len(value.strip()) > limit:
        raise InvalidRecord(f"{field} must contain 1 to {limit} characters.")
    return value.strip()


def score(value, field, maximum=100):
    try:
        n = float(value)
    except (TypeError, ValueError, OverflowError):
        n = math.nan
    if isinstance(value, bool) or not 0 <= n <= maximum:
        raise InvalidRecord(f"{field} must be between 0 and {maximum}.")
    return n


def paise(value, field):
    try:
        amount = Decimal(str(value))
        if amount.is_finite() and 0 <= amount < 10**10 and amount.as_tuple().exponent >= -2:
            return int(amount * 100)
    except InvalidOperation:
        pass
    raise InvalidRecord(f"{field} must be a non-negative amount below ₹10 billion with up to two decimal places.")


def validate(data):
    roll = text(data.get("roll_number"), "Roll number", 50)
    if not re.fullmatch(r"[A-Za-z0-9_-]+", roll):
        raise InvalidRecord("Use letters, digits, underscores or hyphens for the roll number.")
    email = text(data.get("email"), "Email", 254)
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        raise InvalidRecord("Enter a valid email address.")
    year = data.get("year")
    if type(year) is int:
        year = str(year)
    if not isinstance(year, str) or not re.fullmatch(r"[1-9][0-9]?", year.strip()):
        raise InvalidRecord("Year must be a positive whole number from 1 to 99.")
    total = paise(data.get("total_fees", 0), "Total fees")
    paid = paise(data.get("fees_paid", 0), "Fees paid")
    if paid > total:
        raise InvalidRecord("Fees paid cannot exceed total fees.")
    marks = data.get("marks", {})
    if not isinstance(marks, dict):
        raise InvalidRecord("Supply marks as a subject-to-score mapping.")
    subjects = {}
    for subject, value in marks.items():
        key = text(subject, "Subject", 60).lower()
        if key in subjects:
            raise InvalidRecord("A subject may appear only once.")
        subjects[key] = score(value, "Marks")
    attendance = data.get("attendance")
    return {
        "roll_number": roll,
        "name": text(data.get("name"), "Name"),
        "branch": text(data.get("branch"), "Branch", 50).upper(),
        "year": year.strip(),
        "cgpa": score(data.get("cgpa"), "CGPA", 10),
        "email": email,
        "attendance": None if attendance is None else score(attendance, "Attendance"),
        "total_paise": total,
        "paid_paise": paid,
        "version": uuid4().hex,
    }, subjects


class Records:
    def __init__(self, path=None, seed=DEFAULT_SEED):
        self.path = Path(path or os.getenv("RECORDEASE_DB") or DEFAULT_DB)
        # The schema and the initial import commit together, including an empty seed.
        with self.connection(write=True) as db:
            if db.execute("PRAGMA user_version").fetchone()[0] == 1:
                return
            db.execute("""
                CREATE TABLE students (
                    roll_number TEXT PRIMARY KEY COLLATE NOCASE,
                    name TEXT NOT NULL, branch TEXT NOT NULL, year TEXT NOT NULL,
                    cgpa REAL NOT NULL CHECK(cgpa BETWEEN 0 AND 10),
                    email TEXT NOT NULL,
                    attendance REAL CHECK(attendance BETWEEN 0 AND 100),
                    total_paise INTEGER NOT NULL CHECK(total_paise >= 0),
                    paid_paise INTEGER NOT NULL CHECK(paid_paise BETWEEN 0 AND total_paise),
                    version TEXT NOT NULL
                )
            """)
            db.execute("""
                CREATE TABLE marks (
                    roll_number TEXT COLLATE NOCASE REFERENCES students ON DELETE CASCADE,
                    subject TEXT NOT NULL, score REAL NOT NULL CHECK(score BETWEEN 0 AND 100),
                    PRIMARY KEY (roll_number, subject)
                )
            """)
            if seed is not None and Path(seed).exists():
                rows = json.loads(Path(seed).read_text(encoding="utf-8-sig"))
                if not isinstance(rows, list):
                    raise InvalidRecord("Expected a list of students in the JSON file.")
                for index, row in enumerate(rows, 1):
                    try:
                        self._save(db, row)
                    except InvalidRecord as exc:
                        raise InvalidRecord(f"Cannot import student {index}. {exc}") from exc
            db.execute("PRAGMA user_version = 1")

    @contextmanager
    def connection(self, write=False):
        with closing(sqlite3.connect(self.path)) as db:
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA foreign_keys = ON")
            with db:
                # Read the latest version and write changes in one transaction.
                db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
                yield db

    @staticmethod
    def _read(db, roll=None):
        sql = """SELECT roll_number, name, branch, year, cgpa, email, attendance,
                        total_paise / 100.0 AS total_fees, paid_paise / 100.0 AS fees_paid,
                        version FROM students"""
        args = () if roll is None else (roll,)
        clause = "" if roll is None else " WHERE roll_number = ?"
        rows = db.execute(sql + clause + " ORDER BY roll_number", args)
        students = {s["roll_number"]: dict(s, marks={}) for s in rows}
        for number, subject, value in db.execute("SELECT * FROM marks" + clause, args):
            students[number]["marks"][subject] = value
        if roll is not None:
            if not students:
                raise MissingRecord("Student not found.")
            return next(iter(students.values()))
        return list(students.values())

    def list_all(self):
        with self.connection() as db:
            return self._read(db)

    def get(self, roll):
        with self.connection() as db:
            return self._read(db, roll)

    @staticmethod
    def _check_version(current, expected):
        if expected is not None and current["version"] != expected:
            raise Conflict("This record changed. Reload it and try again.")

    def _save(self, db, data, roll=None):
        if not isinstance(data, dict):
            raise InvalidRecord("Expected a JSON object.")
        if roll is not None:
            current = self._read(db, roll)
            expected = data.get("version")
            original = data.get("original")
            if expected is not None and expected != current["version"]:
                fields = data.keys() - {"version", "original"}
                same_student = isinstance(expected, str) and expected.split(".")[0] == current["version"].split(".")[0]
                if (not same_student or not isinstance(original, dict)
                        or any(key not in original or original[key] != current.get(key) for key in fields)):
                    raise Conflict("This record changed. Reload it and try again.")
            if data.get("roll_number", current["roll_number"]) != current["roll_number"]:
                raise InvalidRecord("Roll number cannot be changed.")
            data = {**current, **data}
        student, subjects = validate(data)
        if roll is not None:
            student["version"] = current["version"].split(".")[0] + "." + student["version"]
        number = student["roll_number"]
        if roll is None:
            try:
                db.execute("""
                    INSERT INTO students (roll_number, name, branch, year, cgpa, email,
                                          attendance, total_paise, paid_paise, version)
                    VALUES (:roll_number, :name, :branch, :year, :cgpa, :email,
                            :attendance, :total_paise, :paid_paise, :version)
                """, student)
            except sqlite3.IntegrityError as exc:
                raise InvalidRecord("A student with this roll number already exists.") from exc
        else:
            db.execute("""
                UPDATE students SET name=:name, branch=:branch, year=:year, cgpa=:cgpa,
                    email=:email, attendance=:attendance, total_paise=:total_paise,
                    paid_paise=:paid_paise, version=:version WHERE roll_number=:roll_number
            """, student)
            db.execute("DELETE FROM marks WHERE roll_number = ?", (number,))
        db.executemany("INSERT INTO marks VALUES (?, ?, ?)",
                       [(number, subject, value) for subject, value in subjects.items()])
        return self._read(db, number)

    def add(self, data):
        with self.connection(write=True) as db:
            return self._save(db, data)

    def update(self, roll, data):
        with self.connection(write=True) as db:
            return self._save(db, data, roll)

    def delete(self, roll, version=None):
        with self.connection(write=True) as db:
            self._check_version(self._read(db, roll), version)
            db.execute("DELETE FROM students WHERE roll_number = ?", (roll,))
