@echo off
setlocal EnableExtensions

set "PROJECT_ROOT=%~dp0.."
cd /d "%PROJECT_ROOT%"

echo ========================================
echo   Bilibili Extractor - Launcher
echo ========================================
echo.

echo [1/2] Starting backend (FastAPI :8000) ...
start "Backend" cmd /k "call venv\Scripts\activate && cd backend && uvicorn main:app --host 0.0.0.0 --port 8000"

echo Waiting for backend...
timeout /t 3 >nul

echo [2/2] Starting frontend (Vite :5173) ...
start "Frontend" cmd /k "cd frontend && npm run dev"

echo.
echo Done!
echo   Frontend: http://localhost:5173
echo   Backend:  http://localhost:8000
echo   API Docs: http://localhost:8000/docs
echo.
pause
