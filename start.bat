@echo off
title Local Agentic RAG ^& LLMOps
cd /d "%~dp0"

REM FR : Desactivation de la telemetrie.
REM EN : Disable telemetry.
set HF_HUB_OFFLINE=1
set HF_HUB_DISABLE_TELEMETRY=1
set LANGCHAIN_TRACING_V2=false
set LANGSMITH_TRACING=false
set NEXT_TELEMETRY_DISABLED=1

REM FR : Verification de Docker.
REM EN : Check Docker.
docker info >nul 2>&1
if errorlevel 1 (
    echo ERROR: Docker Desktop is not running.
    pause
    exit /b 1
)

REM FR : Verification d'Ollama.
REM EN : Check Ollama.
curl -fsS http://127.0.0.1:11434/api/tags >nul 2>&1
if errorlevel 1 (
    echo ERROR: Ollama is not running.
    pause
    exit /b 1
)

REM FR : Demarrage de Qdrant.
REM EN : Start Qdrant.
echo Starting Qdrant...
docker compose up -d --pull never
if errorlevel 1 (
    pause
    exit /b 1
)

REM FR : Demarrage du backend.
REM EN : Start backend.
echo Starting backend...
start "RAG Backend" "%~dp0venv-agentic-rag\Scripts\python.exe" -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000

REM FR : Demarrage du frontend.
REM EN : Start frontend.
echo Starting frontend...
start "RAG Frontend" /D "%~dp0frontend" cmd /k "npm run dev -- --hostname 127.0.0.1 --port 3001"

REM FR : Attente avant ouverture du navigateur.
REM EN : Wait before opening the browser.
timeout /t 5 /nobreak >nul
start "" "http://localhost:3001"

exit /b 0