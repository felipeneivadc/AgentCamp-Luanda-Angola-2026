"""Router de pacientes e avaliações de triagem.

Endpoints somente-leitura (GET) para consultar:
    - Pacientes cadastrados (dados de seed em data/patients.json)
    - Avaliações de triagem (criadas automaticamente pelo agente)

Dados são lidos dos arquivos JSON em data/.
"""

import logging

from fastapi import APIRouter, HTTPException

from src.api.tools.functions import (
    get_patient_info,
    list_patients,
    save_assessment,
    _load_json,
)

logger = logging.getLogger(__name__)

router = APIRouter(tags=["assessments"])


# ── Endpoints de Pacientes ──────────────────────────────────────────────────

@router.get("/patients")
async def get_patients():
    """Lista todos os pacientes cadastrados (resumo com id, nome, idade, condições)."""
    return await list_patients()


@router.get("/patients/{patient_id}")
async def get_patient(patient_id: str):
    """Retorna dados completos do paciente + histórico de avaliações."""
    result = await get_patient_info(patient_id)
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    return result


# ── Endpoints de Avaliações ─────────────────────────────────────────────────

@router.get("/assessments")
async def get_assessments():
    """Lista todas as avaliações de triagem registradas."""
    return _load_json("assessments.json")


@router.get("/assessments/{assessment_id}")
async def get_assessment(assessment_id: str):
    """Retorna uma avaliação específica por ID (ex: A001)."""
    assessments = _load_json("assessments.json")
    assessment = next((a for a in assessments if a["id"] == assessment_id), None)
    if not assessment:
        raise HTTPException(status_code=404, detail=f"Avaliação {assessment_id} não encontrada")
    return assessment
