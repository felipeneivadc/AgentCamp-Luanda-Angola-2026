"""Configuração centralizada da aplicação.

Usa Pydantic Settings para carregar variáveis de ambiente do arquivo .env
e validá-las com type hints. Cada atributo da classe Settings corresponde
a uma variável de ambiente (case-insensitive).

Exemplo:
    AZURE_AI_FOUNDRY_ENDPOINT no .env → settings.azure_ai_foundry_endpoint no código

Por que usar Pydantic Settings?
    - Validação automática de tipos (str, int, bool)
    - Valores default quando a variável não existe
    - Carrega .env automaticamente
    - Acesso tipado em todo o código (sem os.getenv espalhado)
"""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Configurações da aplicação carregadas do .env.

    Cada atributo é uma variável de ambiente. Se não estiver definida no .env,
    o valor default é usado. Isso permite rodar sem Azure (modo fallback).
    """

    # ── Azure AI Foundry (Microsoft Agent Framework) ─────────────────────────
    # Credenciais para o LLM que faz a triagem inteligente.
    # Usa DefaultAzureCredential (az login para dev local, Managed Identity em prod).
    # Se não configurado, o app usa o motor de regras como fallback.
    azure_tenant_id: str = ""             # Tenant ID do Azure (força login no tenant correto)
    azure_ai_foundry_endpoint: str = ""   # Endpoint do projeto no AI Foundry
    azure_openai_deployment: str = "grok-4-20-non-reasoning"  # Nome do modelo deployado

    # ── Azure Speech Service ─────────────────────────────────────────────────
    # Credenciais para Speech-to-Text (STT) e Text-to-Speech (TTS).
    # Se não configurado, os endpoints /api/stt e /api/tts retornam 501.
    azure_speech_key: str = ""            # Chave do recurso Speech
    azure_speech_endpoint: str = ""       # Endpoint (custom domain) — preferido sobre region
    azure_speech_region: str = ""         # Região alternativa (ex: eastus, brazilsouth)

    # ── Database ─────────────────────────────────────────────────────────────
    database_url: str = "sqlite:///./data/app.db"  # SQLite local (dev) ou Azure DB (prod)

    # ── App ──────────────────────────────────────────────────────────────────
    app_env: str = "development"          # "development" ou "production"
    log_level: str = "INFO"               # DEBUG, INFO, WARNING, ERROR

    @property
    def llm_configured(self) -> bool:
        """Retorna True se as credenciais do Azure AI Foundry estão preenchidas.

        Usa o Microsoft Agent Framework com FoundryChatClient, que requer
        o endpoint do projeto Foundry e o nome do deployment do modelo.
        Quando False, o Agent Service automaticamente usa o motor de regras.
        """
        return bool(self.azure_ai_foundry_endpoint and self.azure_openai_deployment)

    @property
    def speech_configured(self) -> bool:
        """Retorna True se as credenciais do Azure Speech estão preenchidas.

        Quando False, os endpoints STT/TTS retornam HTTP 501 (Not Implemented).
        """
        return bool(self.azure_speech_key and (self.azure_speech_endpoint or self.azure_speech_region))

    # Configuração do Pydantic Settings:
    #   env_file: carrega variáveis do arquivo .env automaticamente
    #   extra="ignore": ignora variáveis no .env que não têm campo correspondente
    model_config = {"env_file": ".env", "extra": "ignore"}


# Instância singleton — importada em todo o projeto como:
#   from src.api.config import settings
settings = Settings()
