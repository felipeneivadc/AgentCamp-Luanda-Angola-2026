# Arquitetura – Live Agent Health

## Diagrama

```mermaid
flowchart LR

    user[Usuário] --> ui[Streamlit Web App]

    ui --> api[FastAPI - Container]

    subgraph Azure
        api --> agent[Microsoft Agent Framework]

        agent --> llm[Azure AI Foundry - LLM]
        agent --> speech[Azure Speech Service]

        agent --> tools[Tools / Functions - FastAPI]

        tools --> db[(SQLite / JSON ou Azure DB)]
    end
```

## Componentes

| Componente | Tecnologia | Diretório |
|---|---|---|
| **Frontend** | Streamlit | `src/ui/` |
| **API** | FastAPI (container Docker) | `src/api/` |
| **Agente** | Microsoft Agent Framework | `src/agent/` |
| **LLM** | Azure AI Foundry (GPT-4o) | Serviço Azure |
| **Voz** | Azure Speech Service | Serviço Azure |
| **Tools** | Functions registradas no agente | `src/api/tools/` |
| **Banco** | SQLite (dev) / Azure DB (prod) | `src/db/` |
| **Infra** | Terraform / Docker | `infra/` |

## Fluxo

1. Usuário interage via **Streamlit** (chat de texto ou voz)
2. Streamlit envia request para **FastAPI** (`POST /api/chat`)
3. FastAPI invoca o **Microsoft Agent Framework**
4. O agente usa **Azure AI Foundry** para raciocínio (LLM) e **Azure Speech** para voz
5. O agente pode chamar **Tools/Functions** para:
   - **Identificar paciente** pelo nome (`search_patient_by_name`)
   - **Verificar identidade** via CPF ou carteirinha (`verify_patient_identity`)
   - **Carregar histórico** completo (condições, medicações, alergias, avaliações)
   - **Consultar conversas anteriores** do paciente (`get_patient_conversations`)
   - **Salvar avaliação** de triagem (`save_assessment`)
6. Tools persistem dados no **banco** (JSON local ou Azure DB em produção)
7. Resposta volta pelo mesmo caminho até o usuário

## Dados do Paciente

O cadastro de pacientes (`data/patients.json`) inclui:

| Campo | Descrição |
|---|---|
| `id`, `name`, `age`, `gender` | Dados básicos |
| `cpf` | CPF para verificação de identidade |
| `health_plan` | Plano de saúde (operadora + nº carteirinha) ou null |
| `conditions`, `medications`, `allergies` | Histórico clínico |

> A verificação de identidade (CPF ou carteirinha) é obrigatória antes de expor dados sensíveis do paciente.
