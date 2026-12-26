@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo ==================================================
echo   Iniciando Projeto Perfume (Backend + Frontend)
echo ==================================================
echo.

if not exist ".venv\Scripts\uvicorn.exe" (
    echo [ERRO] Ambiente virtual .venv nao encontrado.
    echo Rode: python -m venv .venv ^&^& .venv\Scripts\pip install -r backend\requirements.txt
    pause
    exit /b 1
)

if not exist "frontend\node_modules" (
    echo [AVISO] Instalando dependencias do frontend...
    cd frontend
    call npm install
    cd ..
)

echo [1/2] Subindo API FastAPI em http://127.0.0.1:8000 ...
start "Projeto Perfume - Backend (FastAPI)" cmd /k "cd /d "%~dp0" && .venv\Scripts\uvicorn.exe app.main:app --app-dir backend --reload --port 8000"

echo [2/2] Subindo Site React + 3D em http://localhost:5173 ...
start "Projeto Perfume - Frontend (React + 3D)" cmd /k "cd /d "%~dp0frontend" && npm run dev"

echo.
echo Aguardando servidores iniciarem...
timeout /t 4 /nobreak >nul

echo Abrindo http://localhost:5173 no navegador...
start "" "http://localhost:5173"

echo.
echo Tudo iniciado! Para encerrar, basta fechar as duas janelas abertas.
exit /b 0
