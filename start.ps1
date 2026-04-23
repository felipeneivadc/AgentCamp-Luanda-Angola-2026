# ============================================================================
# start.ps1 — Inicia a aplicação Live Agent Health (API + UI)
# ============================================================================
# Uso:    .\start.ps1
# O que faz:
#   1. Cria .venv se não existir
#   2. Instala dependências
#   3. Copia .env.example → .env se necessário
#   4. Inicia API (FastAPI :8000) e UI (Streamlit :8501)
#   5. Abre o navegador automaticamente
# ============================================================================

$ErrorActionPreference = "Stop"

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  Live Agent Health - Iniciando..." -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# ── 1. Ambiente virtual ──────────────────────────────────────────────────────
if (-not (Test-Path ".venv")) {
    Write-Host "[1/4] Criando ambiente virtual..." -ForegroundColor Yellow
    python -m venv .venv
    Write-Host "      .venv criado" -ForegroundColor Green
} else {
    Write-Host "[1/4] .venv encontrado" -ForegroundColor Green
}

# ── 2. Dependências ──────────────────────────────────────────────────────────
Write-Host "[2/4] Instalando dependencias..." -ForegroundColor Yellow
& .venv\Scripts\pip.exe install -e ".[dev]" --quiet 2>$null
Write-Host "      Dependencias OK" -ForegroundColor Green

# ── 3. Arquivo .env ──────────────────────────────────────────────────────────
if (-not (Test-Path ".env")) {
    Write-Host "[3/4] Criando .env a partir do .env.example..." -ForegroundColor Yellow
    Copy-Item .env.example .env
    Write-Host "      .env criado (edite com suas credenciais Azure)" -ForegroundColor Green
} else {
    Write-Host "[3/4] .env encontrado" -ForegroundColor Green
}

# ── 4. Inicia API + UI ──────────────────────────────────────────────────────
Write-Host "[4/4] Iniciando servicos..." -ForegroundColor Yellow
Write-Host ""

# Libera portas caso algo esteja rodando
Get-NetTCPConnection -LocalPort 8000 -ErrorAction SilentlyContinue |
    Select-Object OwningProcess -Unique |
    ForEach-Object { Stop-Process -Id $_.OwningProcess -Force -ErrorAction SilentlyContinue }

Get-NetTCPConnection -LocalPort 8501 -ErrorAction SilentlyContinue |
    Select-Object OwningProcess -Unique |
    ForEach-Object { Stop-Process -Id $_.OwningProcess -Force -ErrorAction SilentlyContinue }

# Inicia API em background
$api = Start-Process -FilePath ".venv\Scripts\python.exe" `
    -ArgumentList "-m", "uvicorn", "src.api.main:app", "--reload", "--port", "8000" `
    -PassThru -NoNewWindow

# Inicia UI em background
$ui = Start-Process -FilePath ".venv\Scripts\python.exe" `
    -ArgumentList "-m", "streamlit", "run", "src/ui/app.py", "--server.port", "8501" `
    -PassThru -NoNewWindow

# Aguarda inicialização
Start-Sleep -Seconds 3

Write-Host ""
Write-Host "========================================" -ForegroundColor Green
Write-Host "  Aplicacao rodando!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green
Write-Host ""
Write-Host "  API:     http://localhost:8000" -ForegroundColor White
Write-Host "  Swagger: http://localhost:8000/docs" -ForegroundColor White
Write-Host "  UI:      http://localhost:8501" -ForegroundColor White
Write-Host ""
Write-Host "  Pressione Ctrl+C para parar" -ForegroundColor DarkGray
Write-Host ""

# Abre navegador
Start-Process "http://localhost:8501"

# Aguarda Ctrl+C
try {
    Wait-Process -Id $api.Id
} finally {
    Write-Host "`nEncerrando servicos..." -ForegroundColor Yellow
    Stop-Process -Id $api.Id -Force -ErrorAction SilentlyContinue
    Stop-Process -Id $ui.Id -Force -ErrorAction SilentlyContinue
    Write-Host "Servicos encerrados." -ForegroundColor Green
}
