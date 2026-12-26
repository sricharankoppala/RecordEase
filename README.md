# RecordEase

A local student records dashboard built with Python, Flask and vanilla JavaScript. Find a student by name or roll number, filter by branch and check how the visible group’s attendance, CGPA and outstanding fees change.

![Student dashboard](Student-Management-System/docs/dashboard.png)

## Run the web app

Start in a terminal with Python 3.10+ and Git installed.

```bash
git clone https://github.com/sricharankoppala/RecordEase.git
cd RecordEase/Student-Management-System
python -m venv venv
```

Activate the environment in PowerShell with `./venv/Scripts/Activate.ps1` or on macOS and Linux with `source venv/bin/activate`. On systems where Python is named `python3`, use that command to create the environment.

```bash
python -m pip install -r requirements.txt
python app.py
```

Open [the dashboard](http://127.0.0.1:5000). For a quick demo, add a fictional student with total fees of 10,000 and 6,500 paid. Open **View** to check that the balance is 3,500. Edit attendance, filter by branch and refresh to check persistence.

## Explore the project

- [API and test guide](Student-Management-System/README.md) covers the endpoints and validation rules.
- [Flask routes](Student-Management-System/app.py) read and write a local JSON file.
- [Dashboard logic](Student-Management-System/static/js/app.js) handles filtering, forms and totals.
- [Original terminal version](Student-Management-System/main.py) supports basic student fields.

Use fictional records only. This is a local demo without sign-in or access controls. Both interfaces write to the same tracked `students.json` file. Run one at a time and review local changes before committing. The web app serializes writes within one process. A shared deployment would need a database and access controls.
