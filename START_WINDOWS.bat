@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  py -3 -m venv .venv
  if errorlevel 1 goto failed
)
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto failed
".venv\Scripts\python.exe" setup.py
if errorlevel 1 goto failed
echo.
echo Open http://127.0.0.1:5000 in your browser after the server starts.
echo Keep this window open. Press Ctrl+C to stop the server.
echo.
".venv\Scripts\python.exe" app.py
pause
exit /b
:failed
echo.
echo Setup could not finish. Make sure Python 3.11 or newer is installed,
echo with the Python launcher, and you have an internet connection.
echo Read README.md for manual steps.
pause
exit /b 1
