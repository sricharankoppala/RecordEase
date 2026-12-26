import json
import math
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from threading import Lock

from flask import Flask, jsonify, render_template, request

app = Flask(__name__)
DATA_FILE = Path(__file__).with_name("students.json")
write_lock = Lock()


class StorageError(Exception):
    """The record file could not be read or replaced safely."""


def load_data():
    try:
        data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return []
    except (OSError, ValueError) as error:
        raise StorageError from error
    if not isinstance(data, list) or not all(isinstance(row, dict) for row in data):
        raise StorageError
    return data


def save_data(data):
    # Write beside the original so replacement happens on the same filesystem.
    temp = None
    try:
        with NamedTemporaryFile("w", dir=DATA_FILE.parent, encoding="utf-8", delete=False) as file:
            temp = Path(file.name)
            json.dump(data, file, indent=4, allow_nan=False)
        os.replace(temp, DATA_FILE)
    except (OSError, ValueError) as error:
        if temp is not None:
            temp.unlink(missing_ok=True)
        raise StorageError from error


@app.errorhandler(StorageError)
def storage_error(error):
    return jsonify(error="Cannot read or save students.json. Check the file and permissions."), 500


def number(value, field, maximum=None):
    try:
        if isinstance(value, bool):
            raise ValueError
        result = float(value)
    except (TypeError, ValueError, OverflowError):
        raise ValueError(f"Invalid number for {field}.") from None
    if not math.isfinite(result) or result < 0 or (maximum is not None and result > maximum):
        raise ValueError(f"{field} must be between 0 and {maximum}." if maximum else
                         f"{field} must be a finite, nonnegative number.")
    return result


def validate(payload, existing=None):
    if not isinstance(payload, dict) or not payload:
        raise ValueError("Provide a nonempty JSON object.")
    student = dict(existing or {})
    for key in ("roll_number", "name", "year", "branch", "email"):
        value = payload.get(key, student.get(key))
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{key} is required.")
        student[key] = value.strip()
    roll = student["roll_number"]
    if "/" in roll or roll in (".", ".."):
        raise ValueError("Use a roll number that fits one URL segment.")
    if existing is not None and roll != existing["roll_number"]:
        raise ValueError("Roll number cannot be changed.")
    for key, limit in (("cgpa", 10), ("attendance", 100), ("total_fees", None), ("fees_paid", None)):
        default = None if key == "cgpa" else 0
        student[key] = number(payload.get(key, student.get(key, default)), key, limit)
    if student["fees_paid"] > student["total_fees"]:
        raise ValueError("Fees paid cannot exceed total fees.")
    marks = payload.get("marks", student.get("marks", {}))
    if not isinstance(marks, dict):
        raise ValueError("Marks must be a JSON object.")
    student["marks"] = {key: number(score, "marks", 100) for key, score in marks.items()}
    return student


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/students")
def get_students():
    return jsonify(load_data())


@app.post("/api/students")
def add_student():
    try:
        student = validate(request.get_json(silent=True))
    except ValueError as error:
        return jsonify(error=str(error)), 400
    with write_lock:
        data = load_data()
        if any(row.get("roll_number") == student["roll_number"] for row in data):
            return jsonify(error="A student with this Roll Number already exists."), 400
        data.append(student)
        save_data(data)
    return jsonify(message="Student added successfully!", student=student), 201


@app.route("/api/students/<roll_number>", methods=["PUT", "DELETE"])
def change_student(roll_number):
    with write_lock:
        data = load_data()
        for i, row in enumerate(data):
            if row.get("roll_number") != roll_number:
                continue
            if request.method == "DELETE":
                del data[i]
                save_data(data)
                return jsonify(message="Student deleted successfully!")
            try:
                data[i] = validate(request.get_json(silent=True), row)
            except ValueError as error:
                return jsonify(error=str(error)), 400
            save_data(data)
            return jsonify(message="Student updated successfully!", student=data[i])
    return jsonify(error="Student not found."), 404


if __name__ == "__main__":
    app.run()
