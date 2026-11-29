@echo off
cd /d "%~dp0"
if not exist .env copy .env.example .env
if not exist storage mkdir storage
venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8001 --reload
pause
