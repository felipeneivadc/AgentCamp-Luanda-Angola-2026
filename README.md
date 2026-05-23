# 🏥 Live Agent Health

> **Agente de saúde conversacional** construído com **FastAPI**, **Streamlit** e **Azure AI Foundry**.
> Realiza triagem de sintomas por texto e voz, classifica urgência e orienta o paciente.

[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688.svg)](https://fastapi.tiangolo.com/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.40-FF4B4B.svg)](https://streamlit.io/)
[![Azure AI Foundry](https://img.shields.io/badge/Azure_AI_Foundry-LLM-0078D4.svg)](https://learn.microsoft.com/azure/ai-foundry/)

---

## 📋 Índice

- [Visão Geral](#-visão-geral)
- [Arquitetura](#-arquitetura)
- [Pré-requisitos](#-pré-requisitos)
- [Setup Rápido](#-setup-rápido)
- [Estrutura do Projeto](#-estrutura-do-projeto)
- [Variáveis de Ambiente](#-variáveis-de-ambiente)
- [Rodando o Projeto](#-rodando-o-projeto)
- [Testes](#-testes)
- [Docker](#-docker)
- [API Endpoints](#-api-endpoints)
- [Como Funciona a Triagem](#-como-funciona-a-triagem)
- [Tecnologias Utilizadas](#-tecnologias-utilizadas)
- [Infraestrutura (Terraform)](#️-infraestrutura-terraform)
- [Documentação Adicional](#-documentação-adicional)
- [Licença](#-licença)

---

## 🎯 Visão Geral

O **Live Agent Health** é um agente conversacional de saúde que:

1. **Identifica o paciente** pelo nome e valida identidade via CPF ou carteirinha do plano de saúde
2. **Coleta sintomas** do paciente via chat de texto ou voz
3. **Faz perguntas de acompanhamento** para entender melhor o quadro
4. **Consulta histórico** de condições, medicações, avaliações e conversas anteriores
5. **Classifica a urgência** em 4 níveis (baixa, média, alta, emergência)
6. **Orienta o paciente** sobre os próximos passos adequados
7. **Registra avaliações** para consulta posterior

> ⚠️ **Importante:** O agente **não fornece diagnósticos** — apenas triagem e orientação inicial.

---

## 🏗️ Arquitetura

```
┌─────────────┐     HTTP      ┌─────────────────────────────────────────┐
│             │    ──────►    │           FastAPI (Backend)              │
│  Streamlit  │               │                                         │
│  (Frontend) │    ◄──────    │  ┌─────────┐   ┌──────────────────────┐│
│             │     JSON      │  │ Routers │──►│   Agent Service      ││
└─────────────┘               │  └─────────┘   │                      ││
                              │                 │  ┌─────────────────┐ ││
                              │                 │  │ LLM Agent       │ ││
                              │                 │  │ (Agent Framework│ ││
                              │                 │  │  + AI Foundry)  │ ││
                              │                 │  └────────┬────────┘ ││
                              │                 │           │          ││
                              │                 │  ┌────────▼────────┐ ││
                              │                 │  │ Rules Engine    │ ││
                              │                 │  │ (Fallback)      │ ││
                              │                 │  └─────────────────┘ ││
                              │                 └──────────────────────┘│
                              │                                         │
                              │  ┌───────────┐   ┌──────────────────┐  │
                              │  │ Tools/    │──►│ JSON Files /     │  │
                              │  │ Functions │   │ SQLite DB        │  │
                              │  └───────────┘   └──────────────────┘  │
                              │                                         │
                              │  ┌─────────────────────────────────┐   │
                              │  │ Azure Speech Service (STT/TTS)  │   │
                              │  └─────────────────────────────────┘   │
                              └─────────────────────────────────────────┘
```

**Fluxo simplificado:**
1. Usuário interage via **Streamlit** (texto ou voz)
2. Streamlit envia request para **FastAPI** (`POST /api/chat`)
3. FastAPI invoca o **Agent Service** que decide: LLM ou motor de regras
4. Se LLM configurado → usa **Microsoft Agent Framework** com **Azure AI Foundry** (function calling automático)
5. Se não configurado → usa **motor de regras** (fallback determinístico)
6. **Tools** acessam dados (pacientes, avaliações) e persistem resultados
7. Resposta volta pelo mesmo caminho até o usuário

---

## ✅ Pré-requisitos

| Ferramenta | Versão | Obrigatório? | Para quê |
|---|---|---|---|
| **Python** | 3.11+ | ✅ Sim | Runtime da aplicação |
| **pip** | 23+ | ✅ Sim | Gerenciador de pacotes |
| **Git** | qualquer | ✅ Sim | Controle de versão |
| **Azure Subscription** | - | ⚡ Opcional* | AI Foundry + Speech Service |
| **Terraform** | 1.5+ | ⚡ Opcional | Provisionamento de infra no Azure |
| **Docker** | 24+ | ⚡ Opcional | Para deploy containerizado |

> \* Sem Azure, o agente funciona com o **motor de regras** (fallback). Ideal para desenvolvimento local e testes.

---

## 🚀 Setup Rápido

### 1. Clone o repositório

```bash
git clone <url-do-repositorio>
cd 01-live-agent-health
```

### 2. Crie e ative o ambiente virtual

```bash
# Criar o ambiente virtual (boa prática: isola dependências do projeto)
python -m venv .venv

# Ativar no Windows (PowerShell)
.venv\Scripts\Activate.ps1

# Ativar no Windows (CMD)
.venv\Scripts\activate.bat

# Ativar no Linux/macOS
source .venv/bin/activate
```

> 💡 **Por que usar `.venv`?** Evita conflitos entre dependências de projetos diferentes.
> O `.venv/` já está no `.gitignore` — nunca será commitado.

### 3. Instale as dependências

```bash
# Instala o projeto + dependências de desenvolvimento (pytest, ruff, etc.)
pip install -e ".[dev]"
```

> O `-e` (editable) permite que alterações no código sejam refletidas sem reinstalar.

### 4. Configure as variáveis de ambiente

```bash
# Linux/macOS
cp .env.example .env

# Windows (PowerShell)
Copy-Item .env.example .env

# Edite com suas credenciais (se tiver Azure configurado)
# Se não tiver, o agente usará o motor de regras automaticamente
```

### 5. Rode os testes para verificar que tudo funciona

```bash
python -m pytest tests/ -v
```

### 6. Inicie o projeto

```bash
# Terminal 1 — API Backend
uvicorn src.api.main:app --reload --port 8000

# Terminal 2 — Frontend Streamlit
streamlit run src/ui/app.py --server.port 8501
```

Acesse: **http://localhost:8501** (UI) | **http://localhost:8000/docs** (Swagger da API)

---

## 📁 Estrutura do Projeto

```
01-live-agent-health/
│
├── 📄 pyproject.toml          # Configuração do projeto Python (dependências, linting, testes)
├── 📄 requirements.txt        # Dependências pinadas (alternativa ao pyproject.toml)
├── 📄 Dockerfile              # Imagem Docker para deploy
├── 📄 docker-compose.yml      # Orquestração dos containers (API + UI)
├── 📄 Makefile                # Atalhos para comandos comuns (make run, make test, etc.)
├── 📄 .env.example            # Template das variáveis de ambiente
├── 📄 .gitignore              # Arquivos ignorados pelo Git
│
├── 📂 src/                    # ← CÓDIGO-FONTE PRINCIPAL
│   ├── 📂 agent/              #    Motor do agente (cérebro da aplicação)
│   │   ├── agent.py           #    Motor de regras (triagem determinística - fallback)
│   │   ├── llm_agent.py       #    Agente LLM (Microsoft Agent Framework + AI Foundry)
│   │   └── prompts/
│   │       └── system.md      #    System prompt do agente (instruções de triagem)
│   │
│   ├── 📂 api/                #    API REST (FastAPI)
│   │   ├── main.py            #    Ponto de entrada da API (cria o app FastAPI)
│   │   ├── config.py          #    Configurações via variáveis de ambiente
│   │   ├── models/
│   │   │   └── schemas.py     #    Schemas Pydantic (request/response)
│   │   ├── routers/           #    Endpoints organizados por domínio
│   │   │   ├── agent.py       #    POST /api/chat — conversa com o agente
│   │   │   ├── speech.py      #    POST /api/stt e /api/tts — voz
│   │   │   ├── assessments.py #    GET /api/assessments — avaliações
│   │   │   ├── conversations.py #  GET /api/conversations — histórico
│   │   │   └── health.py      #    GET /health — healthcheck
│   │   ├── services/          #    Lógica de negócio (orquestração)
│   │   │   ├── agent_service.py #  Decide: LLM ou regras? Persiste histórico
│   │   │   └── speech_service.py # Integração com Azure Speech (STT/TTS)
│   │   └── tools/
│   │       └── functions.py   #    Tools chamáveis pelo agente (CRUD pacientes/avaliações)
│   │
│   ├── 📂 db/                 #    Camada de dados
│   │   ├── database.py        #    Conexão SQLite e criação de tabelas
│   │   └── models.py          #    Dataclasses para persistência
│   │
│   └── 📂 ui/                 #    Frontend (Streamlit)
│       └── app.py             #    Interface de chat (texto + voz)
│
├── 📂 tests/                  # ← TESTES AUTOMATIZADOS
│   ├── agent/
│   │   ├── test_triage.py     #    Testes do motor de triagem (F03)
│   │   └── test_function_calling.py # Testes de function calling (F06)
│   └── api/
│       ├── test_endpoints.py  #    Testes dos endpoints REST
│       ├── test_assessments.py #   Testes de registro de avaliações (F04)
│       ├── test_conversations.py #  Testes de histórico (F05)
│       └── test_speech.py     #    Testes de voz STT/TTS (F02)
│
├── 📂 data/                   # ← DADOS (JSON para dev, DB para prod)
│   ├── patients.json          #    Pacientes cadastrados (nome, CPF, plano de saúde, condições)
│   ├── assessments.json       #    Avaliações de triagem (sintomas, urgência, recomendação)
│   └── conversations.json     #    Histórico de conversas (mensagens por sessão)
│
├── 📂 docs/                   # ← DOCUMENTAÇÃO
│   ├── architecture.md        #    Diagrama e descrição da arquitetura
│   ├── product-spec.md        #    Especificação do produto (requisitos)
│   └── features/              #    Specs por feature (BDD)
│       ├── F01-chat-texto.md
│       ├── F02-chat-voz.md
│       ├── F03-triagem-sintomas.md
│       ├── F04-registro-avaliacoes.md
│       ├── F05-historico-conversas.md
│       └── F06-consulta-dados-paciente.md
│
└── 📂 infra/                  # ← Infraestrutura como Código (Terraform)
    ├── providers.tf           #    Provedores Azure (azurerm + azapi)
    ├── variables.tf           #    Variáveis de entrada
    ├── main.tf                #    Resource Group, Storage, Key Vault, Log Analytics
    ├── ai.tf                  #    AI Services, AI Hub, AI Project, Model Deployment
    ├── containers.tf          #    ACR, Container Apps (API + UI), RBAC
    ├── outputs.tf             #    URLs e valores de saída
    └── terraform.tfvars.example #  Template de variáveis
```

---

## 🔐 Variáveis de Ambiente

O arquivo `.env` configura toda a aplicação. Veja o `.env.example` para o template completo.

| Variável | Descrição | Obrigatória? |
|---|---|---|
| `AZURE_TENANT_ID` | Tenant do Azure (usado por `start.ps1` e pela task de login para evitar tenant mismatch) | ⚡ Para LLM |
| `AZURE_AI_FOUNDRY_ENDPOINT` | Endpoint do projeto no AI Foundry | ⚡ Para LLM |
| `AZURE_OPENAI_DEPLOYMENT` | Nome do deployment do modelo (ex: `gpt-4o`, `grok-4-20-non-reasoning`) | ⚡ Para LLM |
| `AZURE_SPEECH_KEY` | Chave do Azure Speech Service | ⚡ Para voz |
| `AZURE_SPEECH_ENDPOINT` | Endpoint do Speech (custom domain) | ⚡ Para voz |
| `AZURE_SPEECH_REGION` | Região do Speech (ex: `eastus2`) | ⚡ Para voz |
| `DATABASE_URL` | Connection string do banco | Não (default: SQLite local) |
| `APP_ENV` | Ambiente (`development` / `production`) | Não |
| `LOG_LEVEL` | Nível de log (`DEBUG`, `INFO`, `WARNING`) | Não |

> 💡 Sem as variáveis Azure, o app funciona normalmente com o motor de regras e sem voz.
> O Agent Framework usa `DefaultAzureCredential` — execute `az login` para desenvolvimento local.

---

## ▶️ Rodando o Projeto

### Modo 1: Local (desenvolvimento)

```bash
# Certifique-se que o .venv está ativo
.venv\Scripts\Activate.ps1    # Windows PowerShell

# Inicie a API (com hot-reload)
uvicorn src.api.main:app --reload --port 8000

# Em outro terminal, inicie o frontend
streamlit run src/ui/app.py --server.port 8501
```

### Modo 1b: Script `start.ps1` (Windows, one-click)

```powershell
.\start.ps1
```

O script cria o `.venv` se necessário, instala dependências, copia o `.env.example` para `.env` (se ainda não existir) e sobe API + UI automaticamente.

### Modo 2: Docker Compose (produção/demo)

```bash
# Suba tudo com um comando
docker-compose up --build

# API estará em http://localhost:8000
# UI estará em http://localhost:8501
```

### Modo 3: Usando o Makefile (atalhos)

```bash
make install   # Instala dependências
make run       # Roda API + UI
make test      # Roda testes
make lint      # Verifica estilo do código
make docker    # Sobe com Docker Compose
```

---

## 🧪 Testes

```bash
# Rodar todos os testes
python -m pytest tests/ -v

# Rodar com cobertura de código
python -m pytest tests/ -v --cov=src --cov-report=term-missing

# Rodar apenas testes de um módulo
python -m pytest tests/agent/ -v         # Testes do agente
python -m pytest tests/api/ -v           # Testes da API
```

**Cobertura dos testes:**
- ✅ Motor de triagem (classificação de urgência, fluxo de perguntas)
- ✅ Function calling (tool definitions, invocação de tools pelo LLM)
- ✅ Endpoints REST (chat, healthcheck, erros)
- ✅ Registro de avaliações (persistência automática)
- ✅ Histórico de conversas (mensagens user + assistant)
- ✅ Speech STT/TTS (mock do Azure Speech)

---

## 🐳 Docker

O projeto inclui `Dockerfile` e `docker-compose.yml` prontos para uso.

```bash
# Build e run com Docker Compose
docker-compose up --build

# Apenas build da imagem
docker build -t live-agent-health .

# Run standalone
docker run -p 8000:8000 --env-file .env live-agent-health
```

---

## 📡 API Endpoints

| Método | Rota | Descrição |
|---|---|---|
| `GET` | `/health` | Healthcheck — verifica se a API está no ar |
| `POST` | `/api/chat` | Envia mensagem ao agente e recebe resposta |
| `POST` | `/api/stt` | Speech-to-Text — envia áudio, recebe texto |
| `POST` | `/api/tts` | Text-to-Speech — envia texto, recebe áudio WAV |
| `GET` | `/api/patients` | Lista todos os pacientes cadastrados |
| `GET` | `/api/patients/{id}` | Dados de um paciente + avaliações |
| `GET` | `/api/assessments` | Lista todas as avaliações de triagem |
| `GET` | `/api/assessments/{id}` | Uma avaliação específica |
| `GET` | `/api/conversations` | Lista todas as conversas |
| `GET` | `/api/conversations/{session_id}` | Histórico de uma conversa |

> 📖 Documentação interativa (Swagger): **http://localhost:8000/docs**

---

## 🩺 Como Funciona a Triagem

> ℹ️ O fluxo abaixo (identificação por nome/CPF, consulta de histórico, medicações etc.) depende do **LLM com function calling** habilitado.
> No modo **fallback** (sem Azure AI Foundry), o agente executa apenas a triagem por palavras-chave em [src/agent/agent.py](src/agent/agent.py) — sem identificação de paciente nem consulta de histórico.

```
Paciente: "Olá, meu nome é João Santos"
    │
    ▼
🤖 Agente: [busca paciente pelo nome → encontra P002]
           "Olá, João! Para confirmar sua identidade, pode me
            informar seu CPF ou carteirinha do plano?"
    │
    ▼
Paciente: "987.654.321-00"
    │
    ▼
🤖 Agente: [valida CPF ✅ → carrega histórico completo]
           "Identidade confirmada! Vejo que você tem diabetes tipo 2
            e colesterol alto, e usa metformina e sinvastatina.
            Como posso te ajudar hoje?"
    │
    ▼
Paciente: "Estou com dor de cabeça forte"
    │
    ▼
🤖 Agente: "Entendi. Há quanto tempo esses sintomas começaram?"
    │
    ▼
Paciente: "Há 3 horas"
    │
    ▼
🤖 Agente: "De 0 a 10, qual a intensidade do desconforto?"
    │
    ▼
Paciente: "7"
    │
    ▼
🤖 Agente: "🟡 Urgência média — Agende uma consulta nos próximos dias.
           Se os sintomas piorarem, procure atendimento imediato."
```

> 💡 Se o paciente não quiser se identificar ou não tiver cadastro, o agente continua
> normalmente como atendimento anônimo.

**Níveis de urgência:**

| Nível | Cor | Ação recomendada |
|---|---|---|
| 🟢 Baixa | Verde | Repouso, hidratação, observação |
| 🟡 Média | Amarelo | Agendar consulta em dias |
| 🔴 Alta | Vermelho | Pronto-socorro em horas |
| ⚠️ Emergência | — | SAMU (192) imediatamente |

---

## 🛠️ Tecnologias Utilizadas

| Tecnologia | Uso no projeto |
|---|---|
| **Python 3.11** | Linguagem principal |
| **FastAPI** | API REST (backend) |
| **Streamlit** | Interface web (frontend) |
| **Pydantic** | Validação de dados e schemas |
| **Microsoft Agent Framework** | Orquestração do agente LLM (FoundryChatClient) |
| **Azure AI Foundry** | LLM hospedado para triagem inteligente |
| **Azure Speech** | Conversão voz↔texto (STT/TTS) |
| **SQLite** | Banco de dados local (desenvolvimento) |
| **Docker** | Containerização para deploy |
| **Terraform** | Infraestrutura como código (Azure) |
| **pytest** | Testes automatizados |
| **Ruff** | Linter e formatador de código |

---

## ☁️ Infraestrutura (Terraform)

O diretório `infra/` contém a configuração Terraform para provisionar todos os recursos Azure.

**Recursos provisionados:**
- Resource Group, Storage Account, Key Vault
- AI Services (Speech + LLM), AI Hub, AI Project, Model Deployment
- Container Registry, Container Apps (API + UI)
- RBAC (Managed Identity → Cognitive Services OpenAI User + Azure AI Developer)
- Log Analytics + Application Insights

```bash
cd infra/
cp terraform.tfvars.example terraform.tfvars
# Edite terraform.tfvars com sua subscription_id

terraform init
terraform plan      # Revise as mudanças
terraform apply     # Provisiona os recursos

# Após o apply, veja os outputs:
terraform output api_url
terraform output ui_url
```

> 💡 Os Container Apps usam **Managed Identity** com `DefaultAzureCredential` — sem API keys na produção.

---

## 📚 Documentação Adicional

- [Arquitetura detalhada](docs/architecture.md)
- [Especificação do produto](docs/product-spec.md)
- [Features (specs BDD)](docs/features/)
- [Guia de contribuição](CONTRIBUTING.md)

---

## 📝 Licença

Projeto educacional para demonstração de agentes de IA com Azure AI Foundry.
