@echo off
chcp 65001 >nul
title Alfred - Starting...

echo.
echo  ╔══════════════════════════════════════════════════════════════╗
echo  ║                                                              ║
echo  ║    █████╗ ██████╗ ██████╗ ███████╗███████╗███████╗██╗   ██╗   ║
echo  ║   ██╔══██╗██╔══██╗██╔══██╗██╔════╝██╔════╝██╔════╝╚██╗ ██╔╝   ║
echo  ║   ███████║██████╔╝██████╔╝█████╗  ███████╗█████╗   ╚████╔╝    ║
echo  ║   ██╔══██║██╔══██╗██╔══██╗██╔══╝  ╚════██║██╔══╝    ╚██╔╝     ║
echo  ║   ██║  ██║██║  ██║██║  ██║███████╗███████║███████╗   ██║      ║
echo  ║   ╚═╝  ╚═╝╚═╝  ╚═╝╚═╝  ╚═╝╚══════╝╚══════╝╚══════╝   ╚═╝      ║
echo  ║                                                              ║
echo  ║         Tu asistente de voz personal con IA                  ║
echo  ║         Orbe neural plateado/perlado v0.1                    ║
echo  ║                                                              ║
echo  ╚══════════════════════════════════════════════════════════════╝
echo.

REM Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python no encontrado. Instala Python 3.11+ desde https://python.org
    pause
    exit /b 1
)

REM Check uv
uv --version >nul 2>&1
if errorlevel 1 (
    echo [INFO] uv no encontrado. Instalando...
    pip install uv
)

REM Check Node.js
node --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Node.js no encontrado. Instala Node.js 20+ desde https://nodejs.org
    pause
    exit /b 1
)

echo [INFO] Verificando entorno...

REM Create .env if not exists
if not exist .env (
    echo [INFO] Creando .env desde .env.example...
    copy .env.example .env >nul
    echo.
    echo [IMPORTANTE] Edita el archivo .env con tus claves API:
    echo   - PORCUPINE_ACCESS_KEY (para wake word "Alfred")
    echo   - LLM_API_KEY (OpenRouter, NVIDIA, u OpenAI)
    echo   - TELEGRAM_BOT_TOKEN (opcional, para bot de Telegram)
    echo.
    pause
)

REM Install Python dependencies
echo [INFO] Instalando dependencias Python...
uv sync --extra voice 2>&1 | findstr /V "^$" | findstr /V "^\s*$"

REM Install frontend dependencies
echo [INFO] Instalando dependencias Frontend...
cd frontend
if not exist node_modules (
    npm install 2>&1 | findstr /V "^$" | findstr /V "^\s*$"
)
cd ..

REM Build frontend
echo [INFO] Compilando frontend...
cd frontend
npm run build 2>&1 | findstr /V "^$" | findstr /V "^\s*$"
cd ..

echo.
echo [OK] Todo listo. Iniciando Alfred...
echo.
echo   Controles:
echo   - Di "Alfred" para activar (requiere PORCUPINE_ACCESS_KEY)
echo   - Ctrl+C para detener
echo   - Abre http://127.0.0.1:8765 para la interfaz web
echo.

REM Start backend
start "Alfred Backend" cmd /k "uv run python -m alfred.server"

REM Wait a bit for backend to start
timeout /t 3 >nul

REM Start frontend preview (optional)
start "Alfred Frontend" cmd /k "cd frontend && npm run preview"

echo Alfred iniciado. Presiona Ctrl+C en la ventana del backend para detener.
pause