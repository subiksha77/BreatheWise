@echo off
cd /d "%~dp0"
set FLASK_APP=app.py
set FLASK_DEBUG=1
set APP_ENV=development
python app.py