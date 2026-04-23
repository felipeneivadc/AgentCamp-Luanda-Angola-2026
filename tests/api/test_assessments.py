"""Testes de registro de avaliações (F04)."""

import json
import shutil
from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from src.api.main import app
from src.api.tools.functions import DATA_DIR, _load_json, _save_json
from src.agent.agent import _sessions as triage_sessions

client = TestClient(app)

# Backup/restore dos JSONs para isolar testes
ASSESSMENTS_FILE = DATA_DIR / "assessments.json"
PATIENTS_FILE = DATA_DIR / "patients.json"


@pytest.fixture(autouse=True)
def backup_data():
    """Faz backup dos dados antes e restaura depois de cada teste."""
    backup_a = _load_json("assessments.json")
    backup_p = _load_json("patients.json")
    triage_sessions.clear()
    yield
    _save_json("assessments.json", backup_a)
    _save_json("patients.json", backup_p)
    triage_sessions.clear()


# --- Cenário 1: Salvar avaliação ao fim da triagem ---


class TestSaveAssessment:
    def test_save_assessment_via_triage_flow(self):
        """Triagem completa persiste avaliação automaticamente."""
        initial_count = len(_load_json("assessments.json"))

        # Força usar motor de regras (determinístico)
        with patch("src.api.services.agent_service.settings") as mock_settings:
            mock_settings.llm_configured = False

            r1 = client.post("/api/chat", json={"message": "Estou com dor de cabeça"})
            session_id = r1.json()["session_id"]

            client.post("/api/chat", json={
                "message": "Há 2 horas",
                "session_id": session_id,
            })

            client.post("/api/chat", json={
                "message": "Intensidade 5, sem condições pré-existentes",
                "session_id": session_id,
            })

        # Deve ter criado uma nova avaliação
        updated = _load_json("assessments.json")
        assert len(updated) == initial_count + 1

        new_assessment = updated[-1]
        assert "patient_id" in new_assessment
        assert "urgency" in new_assessment
        assert "symptoms" in new_assessment
        assert "created_at" in new_assessment

    def test_assessment_has_correct_structure(self):
        """Avaliação salva tem patient_id, dados e timestamp."""
        with patch("src.api.services.agent_service.settings") as mock_settings:
            mock_settings.llm_configured = False

            r1 = client.post("/api/chat", json={"message": "Coceira leve no braço"})
            sid = r1.json()["session_id"]
            client.post("/api/chat", json={"message": "1 dia", "session_id": sid})
            client.post("/api/chat", json={"message": "Intensidade 2", "session_id": sid})

        assessments = _load_json("assessments.json")
        last = assessments[-1]
        assert last["patient_id"] == "P000"  # Genérico para POC
        assert isinstance(last["symptoms"], list)
        assert last["urgency"] in ("baixa", "média", "alta", "emergência")


# --- Cenário 2: Consultar avaliação existente ---


class TestQueryAssessments:
    def test_get_patient_info_returns_assessments(self):
        """GET /api/patients/{id} retorna avaliações do paciente."""
        response = client.get("/api/patients/P001")
        assert response.status_code == 200
        data = response.json()
        assert "assessments" in data
        assert isinstance(data["assessments"], list)
        assert data["name"] == "Maria Silva"

    def test_get_patient_not_found(self):
        """GET /api/patients/{id} retorna 404 para paciente inexistente."""
        response = client.get("/api/patients/PXXX")
        assert response.status_code == 404

    def test_list_patients(self):
        """GET /api/patients retorna lista de pacientes."""
        response = client.get("/api/patients")
        assert response.status_code == 200
        patients = response.json()
        assert len(patients) >= 5
        assert all("id" in p and "name" in p for p in patients)

    def test_list_assessments(self):
        """GET /api/assessments retorna todas as avaliações."""
        response = client.get("/api/assessments")
        assert response.status_code == 200
        assessments = response.json()
        assert isinstance(assessments, list)
        assert len(assessments) >= 5

    def test_get_assessment_by_id(self):
        """GET /api/assessments/{id} retorna avaliação específica."""
        response = client.get("/api/assessments/A001")
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == "A001"
        assert data["patient_id"] == "P001"

    def test_get_assessment_not_found(self):
        """GET /api/assessments/{id} retorna 404 para ID inexistente."""
        response = client.get("/api/assessments/AXXX")
        assert response.status_code == 404

    def test_patient_assessments_linked_by_id(self):
        """Avaliações do paciente são vinculadas por patient_id."""
        response = client.get("/api/patients/P004")
        data = response.json()
        for assessment in data["assessments"]:
            assert assessment["patient_id"] == "P004"
