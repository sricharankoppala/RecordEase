# RecordEase API

[Setup and demo](../README.md) · [Routes](app.py) · [SQLite transactions](records.py) · [Terminal client](main.py) · [Dashboard logic](static/js/app.js)

Start the dashboard with `python app.py`. The server listens on `http://127.0.0.1:5000` by default.

| Request | Result |
| --- | --- |
| `GET /api/students` | All records, ordered by roll number |
| `GET /api/students/<roll_number>` | One student with marks and version |
| `POST /api/students` | Create a student and return HTTP 201 |
| `PUT /api/students/<roll_number>` | Change the supplied fields. Roll numbers are fixed. |
| `DELETE /api/students/<roll_number>` | Remove the record and its marks |

## Example request

Send this example as `application/json` to `POST /api/students` in a local test database.

```json
{
  "roll_number": "TEST-42",
  "name": "Demo Student",
  "branch": "CSE",
  "year": "2",
  "email": "student@example.org",
  "cgpa": 8.2,
  "attendance": 72,
  "total_fees": 20000,
  "fees_paid": 15000,
  "marks": {"math": 84, "science": 92}
}
```

The first six fields are required. Fees default to zero. Attendance can be null. A mark of zero is different from an unrecorded mark.

For a partial update, send the fields to change and the latest `version` from the student object. A supplied `marks` object replaces the entire set of marks. Omitting it preserves them. For deletion, send the version as the `version` query parameter. API clients that omit the version skip the stale-edit check.

Errors have a JSON `error` field. Invalid records return 400, missing students return 404 and outdated versions return 409.

## Earlier interface

These screenshots document the first JSON-based version. The current dashboard adds attendance and balance columns, filters and CSV export.

[Dashboard](docs/dashboard.png) · [Student profile](docs/student_profile.png) · [Add student](docs/add_student.png)
