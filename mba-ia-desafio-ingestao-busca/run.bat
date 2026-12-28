@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

set "VENV_PYTHON=%~dp0venv\Scripts\python.exe"
if not exist "%VENV_PYTHON%" (
    echo Ambiente virtual 'venv' nao encontrado. Crie com: python -m venv venv
    exit /b 1
)

set "MODE=%~1"
if "%MODE%"=="" (
    echo.
    echo === Ingestao e Busca Semantica ^(LangChain + pgVector + Gemini^) ===
    echo Escolha como deseja executar:
    echo   [1] CLI obrigatorio ^(docker compose -^> ingest.py -^> chat.py^)
    echo   [2] Interface Web estilizada ^(upload de PDF + fallback + chat^)
    echo   [3] Ambos ^(abre Interface Web em nova janela e inicia o CLI aqui^)
    echo   [0] Sair
    echo.
    set /p "CHOICE=Opcao: "
    if "%CHOICE%"=="1" set "MODE=cli"
    if "%CHOICE%"=="2" set "MODE=web"
    if "%CHOICE%"=="3" set "MODE=both"
    if "%CHOICE%"=="0" exit /b 0
)

if "%MODE%"=="" (
    echo Opcao invalida.
    exit /b 1
)

echo Subindo PostgreSQL + pgVector ^(docker compose up -d^)...
docker compose up -d

if "%MODE%"=="cli" (
    "%VENV_PYTHON%" src\ingest.py
    "%VENV_PYTHON%" src\chat.py
    exit /b %ERRORLEVEL%
)

if "%MODE%"=="web" (
    start "" "http://127.0.0.1:8000"
    "%VENV_PYTHON%" src\web.py
    exit /b %ERRORLEVEL%
)

if "%MODE%"=="both" (
    start "RAG Web UI" cmd /k "cd /d ""%~dp0"" && ""%VENV_PYTHON%"" src\web.py"
    timeout /t 2 /nobreak >nul
    start "" "http://127.0.0.1:8000"
    "%VENV_PYTHON%" src\ingest.py
    "%VENV_PYTHON%" src\chat.py
    exit /b %ERRORLEVEL%
)

echo Modo invalido: %MODE%. Use: cli, web ou both.
exit /b 1
