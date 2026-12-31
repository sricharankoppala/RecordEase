# RecordEase handover

Checkpoint dated 31 December 2026. The repository is [sricharankoppala/RecordEase](https://github.com/sricharankoppala/RecordEase), branch `main`. This update builds on `15ff53b` and fixes dashboard recovery after a failed request for student records. Stay on RecordEase until the owner explicitly authorizes GetSwydd.

## Resume here

1. Open the existing checkout at `C:\Users\chara\Documents\RecordEase` on the original Windows machine, or clone the repository on another machine. A new ChatGPT account needs access to the checkout or GitHub repository. The GitHub copy contains the code, tests and this handover. Local databases, running servers, Git stashes and chat history are separate.
2. From the repository root, run `git status --short --branch`, `git remote -v` and `git log -5 --oneline`. Check for local edits before updating. With a clean working tree on `main`, run `git pull --ff-only origin main`. Read this file again if the branch advanced.
3. Run the checks below from `Student-Management-System`. Use a disposable database for all write tests. Preserve both existing student records.
4. The owner authorized routine RecordEase development, testing and GitHub pushes without repeated confirmation. Check the diff, commit only the intended files, push to `origin main` and compare `git rev-parse HEAD` with `git ls-remote origin refs/heads/main`. Report the commit, tests and data check. Follow the host's access controls.

## Completed work

- Dashboard load failures show unavailable metrics and a Refresh action. Editing filters during an outage preserves the error message. Refresh restores matching rows and totals when the server recovers. A failed list request waits for manual retry.

- `57fa8e5` established the shared SQLite store, validation, dashboard filters and filtered CSV export. The web app and command-line interface (CLI) use the same transactions. The first startup imports `students.json` once. Students and marks occupy separate tables, and fees are stored in paise.
- `eb42cd2` preserves independent edits to the same student. The CLI and dashboard send changed fields, the original record and a version. The store checks the latest values inside a write transaction. A conflicting change or replacement student returns HTTP 409.
- `d45abfd` shows the scope of the dashboard totals above the cards, including the matching count, branch, search and status. Reset restores all records.
- `dd8ef78` lets the dashboard resolve conflicts by field. The editor keeps other changes, fetches the latest record and offers **Keep current** or **Use my edit**. The user confirmed the workflow with a fictional student in two tabs.
- `81f4548` shows how many students contributed to average attendance. Zero counts as recorded. **View missing** selects the existing missing-attendance status while preserving branch and search. It hides when there are no gaps or that status is already selected.
- Fixed **View missing** to count the rows it opens after switching the status. The count and destination both use the current branch and search. Attendance coverage, averages and export still follow the visible table.
- Updated the original checkout to the GitHub implementation and verified both student records in the rendered dashboard and CLI. Compared the stored fields and marks with the earlier local database. The latest attendance demo used five fictional students in a separate temporary database.

## Local data and recovery

- The active file is `Student-Management-System/recordease.sqlite3` unless `RECORDEASE_DB` overrides it. It contains two records on the original machine. The earlier `students.sqlite3` uses a different schema. Keep it as a historical copy. The tracked `students.json` is the original import source and may be stale after edits.
- Both SQLite files are ignored by Git. Keep databases, exports and personal data out of commits. Use the existing local checkout for the live records. For a machine transfer, close the app and CLI and securely copy the active database with the owner's authorization.
- The original checkout has a local stash named `RecordEase local SQLite migration before GitHub sync`. It preserves the superseded implementation. Leave it parked. The current implementation is in `records.py`.
- The last local attendance demo ran at `http://127.0.0.1:58588/` and the regular dashboard at `http://127.0.0.1:64264/`. These are session-specific. Use the fresh demo below if unavailable. Confirm the database path before saving anything.

## Setup and verification

Use Python 3.10+ and Node.js for the JavaScript syntax check. From a fresh checkout in Windows PowerShell, run the following. For an existing checkout, reuse its environment and start in the application directory.

```powershell
git clone https://github.com/sricharankoppala/RecordEase.git
Set-Location RecordEase\Student-Management-System
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -B -m unittest -v
node --check static/js/app.js
git diff --check
```

On the original machine, check the default database without modifying it. Run this from the application directory. Expect `ok` and `2`.

```powershell
python -B -c "import sqlite3; db=sqlite3.connect('file:recordease.sqlite3?mode=ro',uri=True); print(db.execute('PRAGMA integrity_check').fetchone()[0], db.execute('SELECT COUNT(*) FROM students').fetchone()[0]); db.close()"
Get-FileHash recordease.sqlite3
```

## Reproduce the dashboard checks with fictional students

In a separate PowerShell session in the application directory, use the virtual environment's Python or substitute the installed Python with Flask. The environment variable applies only to this session and its children. Stop if seeding fails. The server uses a separate port to avoid a running live dashboard.

```powershell
$env:RECORDEASE_DB = Join-Path $env:TEMP ("RecordEase-" + [guid]::NewGuid() + ".sqlite3")
@"
from records import Records
from test_records import SAMPLE
store = Records(seed=None)
for i, (branch, attendance) in enumerate([("CSE", 0), ("CSE", 90), ("CSE", None), ("ECE", None), ("ECE", None)], 1):
    student = dict(SAMPLE, roll_number=f"DEMO-{i}", name=f"Demo {i}", branch=branch, attendance=attendance)
    if i == 4:
        student["fees_paid"] = student["total_fees"]
    store.add(student)
assert len(store.list_all()) == 5
"@ | .\.venv\Scripts\python.exe -B -
if ($LASTEXITCODE -ne 0) { throw "Demo setup failed" }
.\.venv\Scripts\python.exe -B -m flask --app app:create_app run --host 127.0.0.1 --port 5051
```

1. Open `http://127.0.0.1:5051/`. Verify five demo rows, 45.00% average, **Recorded for 2 of 5 students** and **View 3 missing**.
2. Select **Fees pending**. Verify four visible students and **Recorded for 2 of 4 students**. **View 3 missing** opens three rows, including Demo 4 with its balance paid in full. Reset and select **Attendance below 75%**. Confirm the 0% average and **View 3 missing**. Reset again.
3. Select CSE and search for `Demo`. Expect **View 1 missing**. Click it and verify only Demo 3 appears, both filters remain and the average is a dash. Reset, then search for a nonexistent name to check the empty state.
4. Reset and open Demo 2 in two tabs before saving. In the first tab, change attendance to 85. In the second, change it to 95 and year to 3. Save the first, then the second. Choose **Keep current** and save. Verify attendance 85 and year 3. Repeat with **Use my edit** to check the other path.
5. For a CLI check, run `python main.py` in another terminal only after setting its `RECORDEASE_DB` to the same temporary file. Choose 2 to list students and 6 to exit. Stop the demo with Ctrl+C and close its terminal.

## Test results at checkpoint

| Check | Result |
| --- | --- |
| Python 3.14.3, Flask 3.0.0, SQLite 3.50.4 | 10 of 10 tests passed locally with temporary databases. |
| Node.js 26.13.1 and Git | JavaScript syntax and whitespace checks passed. |
| Original local SQLite database | Integrity check returned ok, two records present. Both local SQLite checksums matched their pre-work values. |
| Earlier browser checks in Edge | Branch and search combinations, zero matches, reset, both conflict choices, repeat conflict, retained edits, attendance coverage and missing-only filtering passed. |
| Latest recovery check in Edge | Two fictional students, a simulated HTTP 404, filter changes during the outage, one manual retry and a legitimate empty search all passed. |
| Attendance shortcut in Edge | Reproduced the original two-versus-three mismatch with **Fees pending**. After the fix, the button matched its destination under every status. Also checked zero attendance, combined filters, focus, Reset and empty results. |
| GitHub Actions | The Tests workflow runs Python 3.12 and the JavaScript syntax check on pushes to main. Local results above are independent of the hosted run. |

## Known limitations and pending work

- The dashboard runs locally without authentication. Use fictional data for demos and keep the server on loopback.
- The API accepts writes without a version, which bypasses stale-edit detection. The built-in editors supply versions. Marks are submitted as a single mapping, so edits to different subjects can require a second save.
- **View missing** replaces the current status with **Attendance missing**. Branch and search remain active.
- The automated suite covers the API and CLI. The regression steps above cover the browser behavior separately.

## Exact next steps

Dashboard recovery and the attendance shortcut are complete. For a recovery regression check, simulate a failed list request on a fictional database. Change a filter, confirm the totals show dashes, restore the endpoint and choose Refresh. Verify that the selected filters and matching rows are restored.

1. Check Git status and fast-forward the checkout as described above.
2. Use the fictional-student demo to repeat the **Fees pending** regression after any filter changes. Confirm the button count equals the number of rows opened and the attendance card still reflects the visible rows.
3. Before publishing a RecordEase change, run the automated suite and JavaScript syntax check, verify the checksums of both local databases, and compare the remote commit with the local commit after pushing.
