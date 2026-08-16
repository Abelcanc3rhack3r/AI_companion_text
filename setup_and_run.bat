@echo off
cd /d %~dp0

echo Installing dependencies...
python -m pip install -r requirements.txt

if not exist .env (
    copy .env.example .env >nul
    echo.
    echo A .env file was created. Open it in Notepad, paste your GEMINI_API_KEY, save, then re-run this file.
    echo (No key? The app still runs in offline Week-1 fallback mode without one.)
    notepad .env
)

start http://localhost:8001
python -m uvicorn main:app --port 8001
