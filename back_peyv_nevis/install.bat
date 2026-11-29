@echo off
cd /d "%~dp0"
py -3.12 -m venv venv
venv\Scripts\python.exe -m pip install --upgrade pip
venv\Scripts\python.exe -m pip install -r requirements.txt
if not exist .env copy .env.example .env
if not exist storage mkdir storage
echo.
echo Installation finished. Edit .env, then run run.bat
pause
