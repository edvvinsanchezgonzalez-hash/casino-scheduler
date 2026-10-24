# Casino Scheduler MVP

Local classroom prototype for Edwin R. Sanchez Gonzalez, ITEC 495. Fictional data only.
Python, Flask, SQLite, HTML and CSS. ChatGPT/Codex assisted with code, tests and documentation.

## Upgrade your existing Windows project

Stop the app with Ctrl+C. Copy your entire current project folder to a separate backup folder.
Copy the supplied source files into your existing casino_scheduler folder and replace matching
files. Keep your existing .venv, .git and instance folders. This package does not contain those folders.
Open PowerShell in that project folder. Run these commands one at a time:

```powershell
.\.venv\Scripts\python.exe upgrade.py
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe demo_data.py
.\.venv\Scripts\python.exe app.py
```

If a dependency is missing, run `.\.venv\Scripts\python.exe -m pip install -r requirements.txt`.
Open http://127.0.0.1:5000 and sign in with your existing account.
Keep the terminal open. Ctrl+C stops the server.
`upgrade.py` backs up the existing database and adds new tables without deleting records.
Tests use temporary databases. `demo_data.py` adds clearly labeled fictional records once.
Use **October 24, 2030** for the demonstration, not today's date.

## First installation only

Install Python 3.11 or newer. In the extracted project folder:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe setup.py
.\.venv\Scripts\python.exe demo_data.py
.\.venv\Scripts\python.exe app.py
```

Choose your own account and password of at least 12 characters. No account is shipped.
On Linux/macOS use `python3` and `.venv/bin/python` in place of the Windows commands.

## What works

- Login, logout, hashed passwords, CSRF protection and a 30-minute idle timeout.
- Dealer and table records, game qualifications, and editable shifts.
- Create, edit and delete assignments and breaks.
- Reject unqualified dealers, closed tables, outside-shift work and overlaps.
- Protect dependent records when changing shifts, tables or qualifications.
- Daily schedule with date/dealer/table filters and coverage warnings.
- Print styling for Letter paper and a read-only activity log.
- Atomic writes, persistent SQLite storage, and a database backup during upgrades.

## Quick demonstration

The supplied fictional records use October 24, 2030, 09:00–17:00, America/Chicago.
Victor Demo and Riley Demo qualify for Blackjack. Jordan Demo does not.
Victor covers DEMO_TRI before and after his 12:00–12:30 break.

1. In Daily schedule select 2030-10-24 and DEMO_TRI, review 09:00–17:00. Click Apply filters.
2. Show the uncovered 12:00–12:30 interval.
3. In Assignments try Jordan Demo at DEMO_TRI, 12:00–12:30 on that date. Save must fail.
4. Change the dealer to Riley Demo and save. This is the relief assignment.
5. Return to Daily schedule with the same filters. The gap is gone.
6. Show Breaks, Activity and Print schedule. Cancel the print dialog after checking it.
7. To repeat the demo, delete only Riley Demo's 12:00–12:30 assignment using its confirmation box.

Relief is manual. To create a new break, first shorten/split the original assignment,
then add the break and assign a different qualified dealer during that interval.
Back-to-back intervals are allowed. Overnight work requires the next date for its end.
A table filter limits shifts/breaks to dealers assigned to that table that day.
Coverage checks all dealers on the selected table, regardless of dealer filter.

## Limits and remaining checks

This is a localhost demonstration, not a deployed casino system. No payroll, automatic
optimization, real employee data, or labor-policy enforcement. Ambiguous/nonexistent
Chicago daylight-saving transition times are rejected. Review coverage one calendar day
at a time. Audit timestamps use UTC; schedule times use America/Chicago. The Activity page
shows the latest 200 events; older events remain stored and have no delete control.
Existing records before upgrade have no retroactive audit history.
Full workload performance, Windows Chrome/Edge, keyboard accessibility and physical print
acceptance checks remain pending for this upgrade. Network HTTPS and stale-edit revision
checks are not implemented. Scheduling conflict checks serialize writes, but an older
nonconflicting edit can still replace a newer edit of the same record.

## Files

- app.py: authentication, existing record forms, app setup.
- scheduling.py: assignments, breaks, shifts, daily schedule and coverage rules.
- db.py / schema.sql: connection, tables, indexes and audit triggers.
- upgrade.py: backup and additive database upgrade.
- setup.py: first account setup. demo_data.py: fictional demonstration records.
- templates / static: HTML pages and CSS.
- tests: integration and migration tests. docs: results and requirement status.
- instance: generated private database and key. Excluded from Git and distribution.

## GitHub

Continue in your existing repository so its history and remote stay intact.
After checking the app, run `git status`, `git add .`, then
`git commit -m "feat: add MVP assignments breaks and daily schedule"` and `git push`.
Do not add database files, passwords or the .venv folder. The supplied .gitignore excludes them.

## References

Flask: https://flask.palletsprojects.com/
SQLite transactions: https://www.sqlite.org/lang_transaction.html
argon2-cffi: https://argon2-cffi.readthedocs.io/
