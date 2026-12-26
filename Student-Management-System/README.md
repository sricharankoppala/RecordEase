# RecordEase application guide

Follow the [installation steps](../README.md#run-the-web-app) first. Run the commands below from the directory containing `app.py`.

## Student API

| Method | Path | Successful response |
| --- | --- | --- |
| GET | `/api/students` | 200 with a JSON array |
| POST | `/api/students` | 201 with the saved student |
| PUT | `/api/students/<roll_number>` | 200 with the updated student |
| DELETE | `/api/students/<roll_number>` | 200 with a confirmation |

A POST needs the six basic fields shown below. Attendance and fees default to zero. Marks default to an empty object.

```json
{
  "roll_number": "DEMO-01",
  "name": "Demo Student",
  "branch": "AIML",
  "year": "2",
  "email": "student@example.org",
  "cgpa": 8.2,
  "attendance": 84,
  "total_fees": 10000,
  "fees_paid": 6500,
  "marks": {"math": 85, "science": 72, "english": 81}
}
```

- Roll numbers are unique, case-sensitive strings. URL-encode them for updates and deletions.
- PUT retains omitted fields. Supplying `marks` replaces the entire marks object. The form edits math, science and English.
- CGPA ranges from 0 to 10. Attendance and marks range from 0 to 100. Fees must be nonnegative and payments cannot exceed total fees.
- Invalid requests and duplicate roll numbers return 400. Missing records return 404. File errors return 500. Back up and inspect the file before repairing malformed JSON.

## Run the tests

```bash
python -m unittest -v test_app
```

The tests use temporary files. The original CLI (`python main.py`) has its own validation and file handling, separate from these web API checks.

## Screenshots

[Dashboard](docs/dashboard.png) · [Student profile](docs/student_profile.png) · [Add student](docs/add_student.png)
