"""Módulo do agente — cérebro da aplicação.

Contém dois motores de triagem:
    - agent.py     → Motor de regras (determinístico, fallback)
    - llm_agent.py → Agente LLM (Azure OpenAI, inteligente)

O agent_service.py decide qual motor usar com base na configuração.
"""
