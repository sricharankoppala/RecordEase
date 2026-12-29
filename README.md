# RecordEase

A student record manager with two ways to use it. The Python command-line tool handles basic records. The Flask dashboard adds attendance, subject marks, and fee balances. Both read and write the same JSON file.

[Web app](Student-Management-System/app.py) · [Command-line tool](Student-Management-System/main.py) · [Student profile](Student-Management-System/docs/student_profile.png) · [Entry form](Student-Management-System/docs/add_student.png)

![RecordEase dashboard with summary totals, search, a branch filter, and student records](Student-Management-System/docs/dashboard.png)

## Try it locally

With Git and Python 3 installed, clone the repository and enter the application folder.

```sh
git clone https://github.com/sricharankoppala/RecordEase.git
cd RecordEase/Student-Management-System
```

**Command line** · Run `python main.py`. It uses only the Python standard library. Choose **1** to add a record, **3** to find it by roll number, and **6** to exit.

**Web dashboard** · Create a virtual environment with `python -m venv .venv`. Activate it with `.\.venv\Scripts\Activate.ps1` in Windows PowerShell or `source .venv/bin/activate` on macOS or Linux. Then run

```sh
python -m pip install -r requirements.txt
python app.py
```

Open [the local dashboard](http://127.0.0.1:5000/). Use **Edit** to add fees and attendance to the record you just created, then choose **View**. For example, a total fee of ₹20,000 and a payment of ₹15,000 should leave ₹5,000 outstanding.

## How a record moves through the app

1. The [browser interface](Student-Management-System/static/js/app.js) sends student details to the [Flask API](Student-Management-System/app.py).
2. The API checks for an existing roll number when adding a student and validates that CGPA is between 0 and 10.
3. Flask saves the record to `students.json`. The dashboard reloads the list and calculates average attendance, average CGPA, and outstanding fees.

| Request | Result |
| --- | --- |
| `GET /api/students` | List all records |
| `POST /api/students` | Add a student with a unique roll number |
| `PUT /api/students/<roll_number>` | Update fields on an existing record |
| `DELETE /api/students/<roll_number>` | Remove a record |

## Design limits

This is a local learning project. Use fictional data because the app has no sign-in and stores records in plain JSON. Run one interface at a time. The command-line tool loads the file at startup, so saving an older copy can overwrite changes made in the browser.
