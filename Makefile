# ============================================================================
# Makefile — Atalhos para comandos comuns do projeto
# ============================================================================
# Uso: make <comando>
#
# Exemplos:
#   make install    → Instala dependências no .venv
#   make run        → Roda API + UI localmente
#   make test       → Roda testes automatizados
#   make lint       → Verifica estilo do código
#   make docker     → Sobe o projeto com Docker Compose
# ============================================================================

# Detecta sistema operacional para ativar .venv corretamente
ifeq ($(OS),Windows_NT)
	VENV_ACTIVATE = .venv\Scripts\activate &&
	PYTHON = .venv\Scripts\python
else
	VENV_ACTIVATE = . .venv/bin/activate &&
	PYTHON = .venv/bin/python
endif

.PHONY: help venv install run api ui test lint format clean docker docker-down

# --- Ajuda (comando padrão) ------------------------------------------------
help: ## Mostra esta ajuda
	@echo.
	@echo  Comandos disponiveis:
	@echo  ───────────────────────────────────────
	@echo  make venv      - Cria ambiente virtual .venv
	@echo  make install   - Instala dependencias (dev)
	@echo  make run       - Roda API + UI localmente
	@echo  make api       - Roda apenas a API (FastAPI)
	@echo  make ui        - Roda apenas a UI (Streamlit)
	@echo  make test      - Roda testes automatizados
	@echo  make lint      - Verifica estilo do codigo
	@echo  make format    - Formata codigo automaticamente
	@echo  make clean     - Remove caches e arquivos temporarios
	@echo  make docker    - Sobe com Docker Compose
	@echo  make docker-down - Para containers Docker
	@echo.

# --- Setup ------------------------------------------------------------------
venv: ## Cria o ambiente virtual .venv
	python -m venv .venv
	@echo ✅ Ambiente virtual criado em .venv/
	@echo    Ative com: .venv\Scripts\Activate.ps1 (Windows) ou source .venv/bin/activate (Linux)

install: ## Instala o projeto com dependências de desenvolvimento
	pip install -e ".[dev]"
	@echo ✅ Dependencias instaladas com sucesso

# --- Desenvolvimento --------------------------------------------------------
run: ## Roda API (porta 8000) e UI (porta 8501) em paralelo
	@echo 🚀 Iniciando API em http://localhost:8000 ...
	@echo 🚀 Iniciando UI em http://localhost:8501 ...
	@echo    (Use Ctrl+C para parar)
	uvicorn src.api.main:app --reload --port 8000 & streamlit run src/ui/app.py --server.port 8501

api: ## Roda apenas a API FastAPI (com hot-reload)
	uvicorn src.api.main:app --reload --port 8000

ui: ## Roda apenas a UI Streamlit
	streamlit run src/ui/app.py --server.port 8501

# --- Qualidade de código ---------------------------------------------------
test: ## Roda testes automatizados com pytest
	python -m pytest tests/ -v

test-cov: ## Roda testes com relatório de cobertura
	python -m pytest tests/ -v --cov=src --cov-report=term-missing

lint: ## Verifica estilo do código com Ruff
	ruff check src/ tests/

format: ## Formata código automaticamente com Ruff
	ruff format src/ tests/
	ruff check --fix src/ tests/

# --- Docker -----------------------------------------------------------------
docker: ## Sobe o projeto com Docker Compose
	docker-compose up --build

docker-down: ## Para e remove containers Docker
	docker-compose down

# --- Limpeza ----------------------------------------------------------------
clean: ## Remove caches e arquivos temporários
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .pytest_cache -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name *.egg-info -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name *.pyc -delete 2>/dev/null || true
	@echo ✅ Cache limpo
