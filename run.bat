@echo off
if not exist .venv py -3.11 -m venv .venv
call .venv\Scripts\activate.bat
if not exist .env copy .env.example .env
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
