"""Tools / Functions — funções exposíveis ao agente via function calling.

Cada função aqui pode ser chamada pelo LLM (via tool definitions em llm_agent.py)
ou diretamente pelos endpoints da API.

Responsabilidades:
    - CRUD de pacientes e avaliações (leitura/escrita em JSON)
    - Persistência de histórico de conversas

ARMAZENAMENTO:
    Os dados são armazenados em arquivos JSON em data/.
    Em produção, seria substituído por Azure SQL, Cosmos DB, etc.
    Essa abordagem simplifica o POC (sem necessidade de banco de dados).
"""

import json
from pathlib import Path

# Caminho absoluto para a pasta data/ (3 níveis acima: tools → api → src → raiz)
DATA_DIR = Path(__file__).resolve().parents[3] / "data"


# ── Helpers de persistência JSON ─────────────────────────────────────────────

def _load_json(filename: str) -> list[dict]:
    """Lê um arquivo JSON da pasta data/ e retorna como lista de dicts."""
    path = DATA_DIR / filename
    if not path.exists():
        return []
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _save_json(filename: str, data: list[dict]) -> None:
    """Salva uma lista de dicts como JSON na pasta data/."""
    path = DATA_DIR / filename
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


# ── Tools de Pacientes ─────────────────────────────────────────────────────

async def get_patient_info(patient_id: str) -> dict:
    """Busca informações de um paciente e suas avaliações anteriores.

    Chamada pelo LLM via function calling quando o usuário pergunta
    sobre um paciente específico (ex: "Quais os dados do paciente P001?").

    Args:
        patient_id: ID do paciente (ex: "P001").

    Returns:
        Dict com dados do paciente + lista de avaliações,
        ou {"error": "..."} se não encontrado.
    """
    patients = _load_json("patients.json")
    patient = next((p for p in patients if p["id"] == patient_id), None)
    if not patient:
        return {"error": f"Paciente {patient_id} não encontrado"}

    # Busca avaliações vinculadas a este paciente
    assessments = _load_json("assessments.json")
    patient_assessments = [a for a in assessments if a["patient_id"] == patient_id]

    return {**patient, "assessments": patient_assessments}


async def list_patients() -> list[dict]:
    """Lista todos os pacientes cadastrados (resumo).

    Retorna apenas campos essenciais (id, nome, idade, condições)
    para não sobrecarregar o contexto do LLM.
    """
    patients = _load_json("patients.json")
    return [
        {"id": p["id"], "name": p["name"], "age": p["age"], "conditions": p["conditions"]}
        for p in patients
    ]


# ── Tools de Avaliações ────────────────────────────────────────────────────

async def save_assessment(patient_id: str, assessment: dict) -> dict:
    """Salva uma nova avaliação de saúde no banco de dados.

    Chamada automaticamente quando a triagem é concluída (pelo agent_service).
    Gera um ID sequencial (A001, A002, etc.) e persiste em assessments.json.

    Args:
        patient_id: ID do paciente ("P000" para anônimo).
        assessment: Dict com symptoms, urgency, recommendation, etc.

    Returns:
        Confirmação com o ID gerado.
    """
    assessments = _load_json("assessments.json")
    new_id = f"A{len(assessments) + 1:03d}"  # A001, A002, A003...
    record = {"id": new_id, "patient_id": patient_id, **assessment}
    assessments.append(record)
    _save_json("assessments.json", assessments)
    return {"saved": True, "id": new_id, "patient_id": patient_id}


# ── Tools de Conversas ─────────────────────────────────────────────────────

async def get_conversation_history(session_id: str) -> dict | None:
    """Recupera histórico de conversa por session_id."""
    conversations = _load_json("conversations.json")
    return next((c for c in conversations if c["session_id"] == session_id), None)


async def save_conversation_message(session_id: str, role: str, content: str) -> None:
    """Persiste uma mensagem (user ou assistant) vinculada ao session_id.

    Se a conversa não existe, cria uma nova com ID sequencial (C001, C002...).
    Se já existe, adiciona a mensagem ao array de messages.

    Args:
        session_id: ID da sessão (UUID gerado pelo agent_service).
        role: "user" ou "assistant".
        content: Texto da mensagem.
    """
    from datetime import datetime, timezone

    conversations = _load_json("conversations.json")
    conv = next((c for c in conversations if c["session_id"] == session_id), None)

    msg = {
        "role": role,
        "content": content,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }

    if conv is None:
        # Primeira mensagem desta sessão — cria nova conversa
        new_id = f"C{len(conversations) + 1:03d}"
        conv = {"id": new_id, "session_id": session_id, "messages": []}
        conversations.append(conv)

    conv["messages"].append(msg)
    _save_json("conversations.json", conversations)
