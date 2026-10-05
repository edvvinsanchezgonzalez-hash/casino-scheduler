# Casino Dealer Scheduling and Table Management

Version 0.1 — initial implementation for Edwin R. Sanchez Gonzalez, ITEC 495.
This is a local classroom prototype. Use fictional records only.
The initial code and tests were prepared with ChatGPT/Codex assistance. Review the code,
run it yourself, and follow your course's attribution rules.

## What works

- Sign in/out, password hashing, server-side sessions, and a 30-minute idle timeout.
- Add, view, and edit dealers and gaming tables; reject missing/duplicate/invalid fields.
- Add/remove game qualifications and reject duplicates.
- Create/list/delete shifts, including overnight work; reject overlaps and inactive dealers.
- Block dealer deactivation while ongoing/future shifts exist.
- Save records in SQLite across restarts; reject invalid changes without partial saves.
- CSRF checks on POST forms, parameterized SQL, and HTML escaping.

## Still to build

Assignment entry and validation, break/relief scheduling, coverage warnings, filtered daily
schedules, printing, audit logs, shift editing, and stale-edit revision protection.
Future assignment-related guards for dealer/table/qualification edits must be added when
assignments exist. Full performance, keyboard, Chrome, and Edge acceptance tests have not
been completed. This is not the final system or a production deployment.

## Start on Windows

1. Install Python 3.11 or newer (include the Python launcher).
2. Extract this ZIP completely. Do not run from inside the ZIP viewer.
3. Open the `casino_scheduler` folder and double-click `START_WINDOWS.bat`.
4. The first run downloads the dependencies and asks you to choose a username/password.
   Password characters do not appear while you type. Use 12–128 characters.
5. When the server starts, open **http://127.0.0.1:5000** and sign in.
6. Keep the command window open while using the application. Press Ctrl+C to stop it.

The launcher was supplied for Windows; automated verification was performed on Linux.
Windows and your browser still need a local check. The included tzdata package provides
America/Chicago time-zone information on Windows.

### Manual Windows commands

Open Command Prompt in the project folder and run:

```bat
py -3 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe setup.py
.venv\Scripts\python.exe app.py
```

On macOS/Linux use `python3 -m venv .venv` and `.venv/bin/python` for subsequent commands.
An internet connection is needed for the initial package installation.
The app binds only to 127.0.0.1 and is intended for localhost HTTP demonstrations.
Network hosting with HTTPS is future work. No passwords are supplied or embedded.

## Try it in five minutes

1. Add dealer `D001`, name `Alex`, Active.
2. Add table `BJ01`, game `Blackjack`, Open.
3. Add the Blackjack qualification to Alex.
4. Add Alex's shift from `2030-10-04 09:00` to `2030-10-04 17:00`.
5. Try another shift from `2030-10-04 16:00` to `2030-10-04 18:00`.
   It must show a conflict and keep only the first shift.
6. Add `2030-10-04 17:00` to `2030-10-04 18:00`. This is allowed.
7. Try deactivating Alex. It must fail while future shifts exist.
8. Stop and restart the application. The records should still be there.

Times use America/Chicago. For overnight shifts enter the following date for the end.
For now, delete and re-enter a shift to correct it. Confirm deletion with the checkbox.

## Run tests

From the project folder:

```bat
.venv\Scripts\python.exe -m pytest -q
```

Tests create temporary databases, not changes to your working database.
See `docs/test_results.txt` for the executed results and `tests/test_app.py` for test inputs.

## Files and how they work

- `app.py`: routes, login checks, validation, and shift rules.
- `db.py` and `schema.sql`: database connections and initial tables.
- `setup.py`: create the database and your account without hardcoded credentials.
- `templates/`: HTML screens with automatically escaped text.
- `static/style.css`: page layout, forms, and visible keyboard focus.
- `tests/test_app.py`: integration tests using the Flask test client.
- `docs/`: test results and requirement progress.
- `.gitignore`: prevents databases, secrets, caches, and virtual environments from being committed.
- `instance/`: created at runtime; contains private database and secret key, never shipped.

There is no public JSON API. Browser routes are `/login`, `/logout`, `/`, `/dealers`, `/tables`,
`/qualifications`, and `/shifts`. GET displays a page; POST submits a change with a CSRF token.
Login uses a temporary form token before authentication. Other routes require sign-in.
SQLite transactions protect shift overlap checks against simultaneous submissions.

## Version control and GitHub

The ZIP includes a real local `.git` repository on `main` with the initial development commits.
These commits were made during this preparation session, not over earlier weeks.
No GitHub repository has been published and no remote URL is configured.
Follow `GITHUB_SETUP.md` to publish the existing history and add your real repository URL
to the report. Continue making meaningful commits as you develop the project.

## References

- Flask testing: https://flask.palletsprojects.com/en/stable/testing/
- argon2-cffi: https://argon2-cffi.readthedocs.io/en/stable/howto.html
- SQLite transactions: https://www.sqlite.org/lang_transaction.html
- GitHub import guide: https://docs.github.com/en/migrations/importing-source-code/using-the-command-line-to-import-source-code/adding-locally-hosted-code-to-github
