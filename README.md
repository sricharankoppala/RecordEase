# RecordEase

RecordEase is a local student record manager built with **Python, Flask, SQLite and vanilla JavaScript**. Add a student from the terminal, open their record in the dashboard, and track marks, attendance and fee payments. Both interfaces use the same database.

[Dashboard](Student-Management-System/templates/index.html) · [Storage and validation](Student-Management-System/records.py) · [Flask API](Student-Management-System/app.py) · [Tests](Student-Management-System/test_records.py)

## Try it in two minutes

With Git and Python 3.10+ installed, run the following commands.

```sh
git clone https://github.com/sricharankoppala/RecordEase.git
cd RecordEase/Student-Management-System
python -m venv .venv
```

Activate the environment with `.\.venv\Scripts\Activate.ps1` in Windows PowerShell or `source .venv/bin/activate` on macOS or Linux. Then start the app.

```sh
python -m pip install -r requirements.txt
python app.py
```

Open [RecordEase on localhost](http://127.0.0.1:5000/). Use fictional data. This learning project has no sign-in or access controls.

1. Add a student with a unique roll number, 72% attendance, ₹20,000 total fees and ₹15,000 paid.
2. Select **Attendance below 75%**. Check that the student appears with a ₹5,000 balance. **View missing** switches the status to **Attendance missing** and shows how many records it will open under the current branch and search filters.
3. Choose **Export CSV** to download only the matching records. Dashboard totals follow the same filters.
4. Run `python main.py` in another terminal from the same folder. Choose **3** and search for the roll number. This interface only needs the Python standard library.

## What changed when I moved beyond JSON

The original terminal app loaded all records once and rewrote the file after each edit. If the dashboard made a change in between, that change could be lost. The [shared store](Student-Management-System/records.py) now updates one student at a time inside a SQLite transaction.

- **Students and marks** live in separate tables joined by roll number. Deleting a student also removes their marks.
- **Payments** are stored in whole paise. Both interfaces share the same validation rules, including case-insensitive roll numbers and a CGPA range of 0–10.
- **Concurrent edits** carry a version value. Edits to different fields can save independently. When the same field changes, the dashboard shows the current value and your edit side by side. Choose which to keep and save again. Other edits stay in the form.

## Data and upgrades

On first run, RecordEase creates `recordease.sqlite3` beside the scripts and imports the existing `students.json` once. The JSON stays unchanged. If a record fails validation, the import rolls back and identifies the row to correct. Later changes are stored only in SQLite.

Before upgrading a local checkout, back up any personal JSON file. Keep the SQLite file out of Git. To back up current records, close both interfaces and copy the database. Set `RECORDEASE_DB` to use a different database path.

## Tests

Run `python -m unittest -v` inside `Student-Management-System` after installing the dependencies. Each test uses a temporary database. The suite covers importing old data, validation, simultaneous edits, terminal updates, and the Flask endpoints.

See the [API guide](Student-Management-System/README.md) for request examples and the original dashboard screenshots.
