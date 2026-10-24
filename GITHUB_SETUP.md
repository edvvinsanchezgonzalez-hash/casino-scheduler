# Continue your existing GitHub project

Use the existing casino_scheduler project folder with its .git directory.
Copy the upgraded source files there after backing up the folder. Do not create a new
repository or replace .git, .venv or instance.

After upgrading, testing and checking the app, run in PowerShell:

```powershell
git status
git add .
git commit -m "feat: add MVP assignments breaks and daily schedule"
git push
```

Check the changed files before committing. Database files, .venv, secret keys and caches
are excluded by .gitignore. Your existing repository is:
https://github.com/edvvinsanchezgonzalez-hash/casino-scheduler
