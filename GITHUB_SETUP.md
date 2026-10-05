# Put the project on your GitHub account

The project already has local Git history. Publishing requires your GitHub sign-in.
Do not upload the ZIP itself as a substitute for the source repository.

## Using GitHub Desktop

1. Install/open GitHub Desktop and sign in to your own account.
2. Extract the ZIP. Select **File > Add local repository** and choose the extracted
   `casino_scheduler` folder (the folder containing `app.py` and `.git`).
3. Select **Publish repository**. Use the name `casino-dealer-scheduler`.
4. Keep it private unless your instructor requires public access. If private, give your
   instructor access through the repository's collaborator settings.
5. Open it on GitHub. Copy its real URL into the report's Repository URL line and submit
   that link with the report. Confirm the source files and commit history appear.

If Desktop says the folder is not a Git repository, check that the ZIP was fully extracted
and that you selected the inner `casino_scheduler` folder. The `.git` folder is hidden.

## Future changes

Set your own Git name/email in Desktop's settings. Create a feature branch, make a useful
change, test it, commit with a clear message, and merge to `main` when ready.
Examples: `feat: add table assignments`, `fix: reject overlapping breaks`.
The initial commits identify Codex as their author; do not rewrite or backdate them.

Do not commit `instance/`, `.venv/`, passwords, or real casino data.
