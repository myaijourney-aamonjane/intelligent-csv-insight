# Script de Inicializacao - CSV Insight AI
$ProjectRoot = $PSScriptRoot

Write-Host "========================================================" -ForegroundColor Cyan
Write-Host "        Iniciando CSV Insight AI Platform" -ForegroundColor Cyan
Write-Host "========================================================" -ForegroundColor Cyan
Write-Host ""

Write-Host "[1/2] A iniciar o Backend (FastAPI + Agentes IA) no venv..." -ForegroundColor Green
Start-Process cmd -ArgumentList "/k", "cd /d ""$ProjectRoot\backend"" && call venv\Scripts\activate.bat && uvicorn app.main:app --reload --host 127.0.0.1 --port 8000"

Write-Host "[2/2] A iniciar o Frontend (Vite + React)..." -ForegroundColor Green
Start-Process cmd -ArgumentList "/k", "cd /d ""$ProjectRoot\frontend"" && npm run dev"

Write-Host ""
Write-Host "========================================================" -ForegroundColor Yellow
Write-Host "  Plataforma iniciada com sucesso!" -ForegroundColor Yellow
Write-Host "  - Frontend UI:  http://localhost:5173" -ForegroundColor White
Write-Host "  - Backend API:  http://127.0.0.1:8000" -ForegroundColor White
Write-Host "  - Swagger Docs: http://127.0.0.1:8000/docs" -ForegroundColor White
Write-Host "========================================================" -ForegroundColor Yellow
