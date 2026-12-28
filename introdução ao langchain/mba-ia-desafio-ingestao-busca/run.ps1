param(
    [ValidateSet("", "cli", "web", "both")]
    [string]$Mode = ""
)

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$VenvPython = Join-Path $PSScriptRoot "venv\Scripts\python.exe"
if (-not (Test-Path $VenvPython)) {
    Write-Host "Ambiente virtual 'venv' não encontrado. Crie com: python -m venv venv" -ForegroundColor Red
    exit 1
}

function Start-Database {
    Write-Host "Subindo PostgreSQL + pgVector (docker compose up -d)..." -ForegroundColor Cyan
    docker compose up -d
}

if ([string]::IsNullOrWhiteSpace($Mode)) {
    Write-Host ""
    Write-Host "=== Ingestão e Busca Semântica (LangChain + pgVector + Gemini) ===" -ForegroundColor Cyan
    Write-Host "Escolha como deseja executar:"
    Write-Host "  [1] CLI obrigatório (docker compose -> ingest.py -> chat.py)"
    Write-Host "  [2] Interface Web estilizada (upload de PDF + fallback + chat)"
    Write-Host "  [3] Ambos (abre a Interface Web em nova janela e inicia o CLI aqui)"
    Write-Host "  [0] Sair"
    Write-Host ""
    $choice = Read-Host "Opção"
    switch ($choice) {
        "1" { $Mode = "cli" }
        "2" { $Mode = "web" }
        "3" { $Mode = "both" }
        "0" { exit 0 }
        default {
            Write-Host "Opção inválida." -ForegroundColor Red
            exit 1
        }
    }
}

Start-Database

switch ($Mode) {
    "cli" {
        Write-Host "`nExecutando ingestão do PDF padrão..." -ForegroundColor Cyan
        & $VenvPython src\ingest.py
        Write-Host "`nIniciando chat via CLI..." -ForegroundColor Cyan
        & $VenvPython src\chat.py
    }
    "web" {
        Write-Host "`nIniciando Interface Web em http://127.0.0.1:8000 ..." -ForegroundColor Cyan
        Start-Process "http://127.0.0.1:8000"
        & $VenvPython src\web.py
    }
    "both" {
        Write-Host "`nAbrindo Interface Web em nova janela (http://127.0.0.1:8000)..." -ForegroundColor Cyan
        Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$PSScriptRoot'; & '$VenvPython' src\web.py"
        Start-Sleep -Seconds 2
        Start-Process "http://127.0.0.1:8000"
        Write-Host "`nExecutando ingestão do PDF padrão..." -ForegroundColor Cyan
        & $VenvPython src\ingest.py
        Write-Host "`nIniciando chat via CLI nesta janela..." -ForegroundColor Cyan
        & $VenvPython src\chat.py
    }
}
