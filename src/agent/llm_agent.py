"""Agente LLM — triagem inteligente usando Microsoft Agent Framework.

Este módulo implementa a triagem usando o Microsoft Agent Framework com
FoundryChatClient, conectado ao Azure AI Foundry. Diferente do motor de
regras (agent.py), aqui o modelo conduz a conversa de forma natural,
faz perguntas contextualmente relevantes e pode consultar dados do
paciente via function calling (tools).

CONCEITOS-CHAVE:
    1. **FoundryChatClient** — Cliente do Agent Framework para modelos no Foundry
    2. **Agent** — Orquestrador que gerencia tools, sessões e conversas
    3. **Tools** — Funções Python com type hints usadas como function calling
    4. **Sessions** — Histórico mantido pelo framework por sessão

QUANDO É USADO:
    - Quando AZURE_AI_FOUNDRY_ENDPOINT e AZURE_OPENAI_DEPLOYMENT estão no .env
    - Ativado automaticamente pelo agent_service.py (settings.llm_configured)
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Annotated

from agent_framework import Agent
from agent_framework.foundry import FoundryChatClient
from azure.identity import DefaultAzureCredential

from src.api.config import settings

logger = logging.getLogger(__name__)

# Caminho do system prompt (instruções de triagem para o LLM)
SYSTEM_PROMPT_PATH = Path(__file__).parent / "prompts" / "system.md"

# Sessões do Agent Framework, indexadas por session_id
_sessions: dict[str, object] = {}

# Instância singleton do Agent (criada sob demanda)
_agent: Agent | None = None
_client: FoundryChatClient | None = None


# ── Tools (funções expostas ao agente via function calling) ──────────────────
# O Agent Framework descobre automaticamente o schema a partir dos type hints
# e docstrings. Não é necessário definir TOOL_DEFINITIONS manualmente.

def get_patient_info(
    patient_id: Annotated[str, "ID do paciente (ex: P001)"],
) -> str:
    """Busca informações de um paciente e suas avaliações anteriores pelo ID."""
    from src.api.tools.functions import _load_json

    patients = _load_json("patients.json")
    patient = next((p for p in patients if p["id"] == patient_id), None)
    if not patient:
        return json.dumps({"error": f"Paciente {patient_id} não encontrado"}, ensure_ascii=False)

    assessments = _load_json("assessments.json")
    patient_assessments = [a for a in assessments if a["patient_id"] == patient_id]
    result = {**patient, "assessments": patient_assessments}
    return json.dumps(result, ensure_ascii=False)


def list_patients() -> str:
    """Lista todos os pacientes cadastrados com resumo (id, nome, idade, condições)."""
    from src.api.tools.functions import _load_json

    patients = _load_json("patients.json")
    summary = [
        {"id": p["id"], "name": p["name"], "age": p["age"], "conditions": p["conditions"]}
        for p in patients
    ]
    return json.dumps(summary, ensure_ascii=False)


def save_assessment(
    patient_id: Annotated[str, "ID do paciente (P000 para anônimo)"],
    symptoms: Annotated[str, "Sintomas relatados pelo paciente"],
    urgency: Annotated[str, "Nível de urgência: baixa, média, alta ou emergência"],
    recommendation: Annotated[str, "Recomendação ao paciente"],
) -> str:
    """Salva uma avaliação de saúde com a classificação de urgência."""
    from src.api.tools.functions import _load_json, _save_json

    assessments = _load_json("assessments.json")
    new_id = f"A{len(assessments) + 1:03d}"
    record = {
        "id": new_id,
        "patient_id": patient_id,
        "symptoms": symptoms,
        "urgency": urgency,
        "recommendation": recommendation,
    }
    assessments.append(record)
    _save_json("assessments.json", assessments)
    return json.dumps({"saved": True, "id": new_id}, ensure_ascii=False)


def search_patient_by_name(
    name: Annotated[str, "Nome (ou parte do nome) do paciente para buscar"],
) -> str:
    """Busca pacientes pelo nome. Retorna lista de pacientes cujo nome contém o texto informado (ignora acentos)."""
    import unicodedata
    from src.api.tools.functions import _load_json

    def _normalize(text: str) -> str:
        """Remove acentos e converte para minúsculo."""
        nfkd = unicodedata.normalize("NFKD", text)
        return "".join(c for c in nfkd if not unicodedata.combining(c)).lower()

    patients = _load_json("patients.json")
    query = _normalize(name)
    matches = [
        {"id": p["id"], "name": p["name"], "age": p["age"], "conditions": p["conditions"]}
        for p in patients
        if query in _normalize(p["name"])
    ]
    if not matches:
        return json.dumps({"error": f"Nenhum paciente encontrado com nome '{name}'"}, ensure_ascii=False)
    return json.dumps(matches, ensure_ascii=False)


def verify_patient_identity(
    patient_id: Annotated[str, "ID do paciente encontrado pela busca (ex: P002)"],
    cpf: Annotated[str | None, "CPF informado pelo paciente (ex: 987.654.321-00)"] = None,
    health_plan_card: Annotated[str | None, "Número da carteirinha do plano de saúde"] = None,
) -> str:
    """Valida a identidade do paciente comparando CPF ou carteirinha do plano de saúde com o cadastro."""
    import re
    from src.api.tools.functions import _load_json

    patients = _load_json("patients.json")
    patient = next((p for p in patients if p["id"] == patient_id), None)
    if not patient:
        return json.dumps({"verified": False, "reason": "Paciente não encontrado"}, ensure_ascii=False)

    # Normaliza CPF removendo pontos e traços para comparação
    def _clean_cpf(value: str) -> str:
        return re.sub(r"[.\-\s]", "", value)

    if cpf:
        if _clean_cpf(cpf) == _clean_cpf(patient.get("cpf", "")):
            return json.dumps({"verified": True, "patient_id": patient_id, "name": patient["name"]}, ensure_ascii=False)
        return json.dumps({"verified": False, "reason": "CPF não confere com o cadastro"}, ensure_ascii=False)

    if health_plan_card:
        plan = patient.get("health_plan")
        if plan and health_plan_card.strip().upper() == plan.get("card_number", "").upper():
            return json.dumps({"verified": True, "patient_id": patient_id, "name": patient["name"]}, ensure_ascii=False)
        return json.dumps({"verified": False, "reason": "Carteirinha não confere com o cadastro"}, ensure_ascii=False)

    return json.dumps({"verified": False, "reason": "Nenhum documento informado para verificação"}, ensure_ascii=False)


def get_conversation_history(
    session_id: Annotated[str, "ID da sessão de conversa"],
) -> str:
    """Recupera histórico de conversa por session_id."""
    from src.api.tools.functions import _load_json

    conversations = _load_json("conversations.json")
    conv = next((c for c in conversations if c["session_id"] == session_id), None)
    return json.dumps(conv or {"error": "Conversa não encontrada"}, ensure_ascii=False)


def get_patient_conversations(
    patient_id: Annotated[str, "ID do paciente (ex: P001)"],
) -> str:
    """Recupera todas as conversas anteriores de um paciente pelo patient_id."""
    from src.api.tools.functions import _load_json

    conversations = _load_json("conversations.json")
    patient_convs = [c for c in conversations if c.get("patient_id") == patient_id]
    if not patient_convs:
        return json.dumps({"error": f"Nenhuma conversa encontrada para o paciente {patient_id}"}, ensure_ascii=False)
    return json.dumps(patient_convs, ensure_ascii=False)


def _get_system_prompt() -> str:
    """Carrega o system prompt do arquivo prompts/system.md."""
    return SYSTEM_PROMPT_PATH.read_text(encoding="utf-8")


async def _get_agent() -> Agent:
    """Retorna a instância singleton do Agent (cria na primeira chamada)."""
    global _agent, _client

    if _agent is not None:
        return _agent

    credential_kwargs = {}
    if settings.azure_tenant_id:
        credential_kwargs["additionally_allowed_tenants"] = [settings.azure_tenant_id]

    _client = FoundryChatClient(
        project_endpoint=settings.azure_ai_foundry_endpoint,
        model=settings.azure_openai_deployment,
        credential=DefaultAzureCredential(
            exclude_shared_token_cache_credential=True,
            **({"authority": f"https://login.microsoftonline.com/{settings.azure_tenant_id}"} if settings.azure_tenant_id else {}),
        ),
    )

    _agent = Agent(
        client=_client,
        name="HealthAgent",
        instructions=_get_system_prompt(),
        tools=[
            get_patient_info,
            list_patients,
            search_patient_by_name,
            verify_patient_identity,
            save_assessment,
            get_conversation_history,
            get_patient_conversations,
        ],
    )

    await _agent.__aenter__()
    return _agent


# ── Função principal ─────────────────────────────────────────────────────────

async def chat_with_llm(session_id: str, user_message: str) -> str:
    """Envia mensagem ao agente e retorna a resposta.

    Usa o Microsoft Agent Framework com FoundryChatClient.
    Sessões são mantidas pelo framework para multi-turn conversation.

    Args:
        session_id: ID da sessão (para manter histórico).
        user_message: Texto enviado pelo paciente.

    Returns:
        Texto de resposta do agente (str).
    """
    agent = await _get_agent()

    # Recupera ou cria sessão para multi-turn conversation
    if session_id not in _sessions:
        _sessions[session_id] = agent.create_session()

    session = _sessions[session_id]

    # Executa com streaming desabilitado (resposta via API síncrona)
    result = await agent.run(user_message, session=session)
    return result.text or "Desculpe, não consegui processar sua mensagem."


def clear_session(session_id: str) -> None:
    """Remove histórico de uma sessão (libera memória)."""
    _sessions.pop(session_id, None)
