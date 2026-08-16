@echo off
TITLE CSV Insight AI - Launcher
echo ========================================================
echo         Iniciando CSV Insight AI Platform
echo ========================================================
echo.

set PROJECT_ROOT=%~dp0
cd /d "%PROJECT_ROOT%"

echo [1/2] A iniciar o Backend (FastAPI + Agentes IA) no venv...
start "CSV Insight AI - Backend" cmd /k "cd /d "%PROJECT_ROOT%backend" && call venv\Scripts\activate.bat && uvicorn app.main:app --reload --host 127.0.0.1 --port 8000"

echo [2/2] A iniciar o Frontend (Vite + React)...
start "CSV Insight AI - Frontend" cmd /k "cd /d "%PROJECT_ROOT%frontend" && npm run dev"

echo.
echo ========================================================
echo  Plataforma iniciada com sucesso!
echo  - Frontend UI:  http://localhost:5173
echo  - Backend API:  http://127.0.0.1:8000
echo  - Swagger Docs: http://127.0.0.1:8000/docs
echo ========================================================
echo.
