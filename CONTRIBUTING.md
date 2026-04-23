# 🤝 Contribuindo — Live Agent Health

Guia rápido para quem quer entender e contribuir com o projeto.

---

## 📦 Setup do Ambiente

```bash
# 1. Clone o repositório
git clone <url-do-repositorio>
cd 01-live-agent-health

# 2. Crie o ambiente virtual
python -m venv .venv

# 3. Ative o ambiente virtual
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# Linux/macOS:
source .venv/bin/activate

# 4. Instale com dependências de desenvolvimento
pip install -e ".[dev]"

# 5. Copie e configure o .env
cp .env.example .env

# 6. Verifique que tudo funciona
python -m pytest tests/ -v
```

---

## 🧪 Testes

Sempre rode os testes antes de fazer commit:

```bash
# Todos os testes
python -m pytest tests/ -v

# Com cobertura
python -m pytest tests/ -v --cov=src --cov-report=term-missing

# Apenas um módulo
python -m pytest tests/agent/test_triage.py -v
```

**Regras:**
- Todo código novo deve ter testes correspondentes
- Testes ficam em `tests/` espelhando a estrutura de `src/`
- Use `pytest.fixture` para setup/teardown compartilhado
- Use `unittest.mock.patch` para isolar dependências externas (Azure, etc.)

---

## 🔍 Estilo de Código

O projeto usa **Ruff** como linter e formatador (substitui flake8 + black + isort):

```bash
# Verificar estilo
ruff check src/ tests/

# Formatar automaticamente
ruff format src/ tests/

# Corrigir problemas automaticamente
ruff check --fix src/ tests/
```

**Configuração** está no `pyproject.toml`:
- Linha máxima: 100 caracteres
- Target: Python 3.11
- Regras ativas: E, F, I, N, UP, B, SIM

---

## 📂 Organização do Código

```
src/
├── agent/       → Lógica do agente (regras + LLM)
├── api/         → FastAPI (routers, services, models, tools)
├── db/          → Banco de dados (SQLite)
└── ui/          → Streamlit (frontend)
```

**Convenções:**
- **Routers** (`api/routers/`) → apenas recebem request e delegam para services
- **Services** (`api/services/`) → lógica de orquestração e negócio
- **Tools** (`api/tools/`) → funções chamáveis pelo agente (CRUD de dados)
- **Agent** (`agent/`) → cérebro do agente (LLM ou regras)

---

## 🔀 Fluxo de Trabalho

1. Crie uma branch: `git checkout -b feature/minha-feature`
2. Implemente com testes
3. Rode `ruff check` e `pytest`
4. Faça commit com mensagem clara
5. Abra um Pull Request

---

## 💡 Dicas

- **Sem Azure?** O agente funciona com o motor de regras (fallback automático)
- **Swagger:** Acesse `http://localhost:8000/docs` para testar endpoints
- **Hot reload:** `uvicorn --reload` recarrega automaticamente ao salvar
- **Dados de teste:** Os arquivos em `data/` são seed data para desenvolvimento
