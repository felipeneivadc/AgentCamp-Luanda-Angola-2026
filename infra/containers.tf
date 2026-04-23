# ============================================================================
# containers.tf — ACR + Container Apps (API + UI)
# ============================================================================
# Provisiona a infraestrutura de containers:
#   - Azure Container Registry (ACR) para armazenar imagens Docker
#   - Container Apps Environment (rede + logging compartilhados)
#   - Container App: API (FastAPI na porta 8000)
#   - Container App: UI (Streamlit na porta 8501)
# ============================================================================

# ── Azure Container Registry ────────────────────────────────────────────────

resource "azurerm_container_registry" "main" {
  name                = "cr${var.project_name}${var.environment}"
  resource_group_name = azurerm_resource_group.main.name
  location            = azurerm_resource_group.main.location
  sku                 = "Basic"
  admin_enabled       = true
  tags                = local.default_tags
}

# ── Container Apps Environment ───────────────────────────────────────────────

resource "azurerm_container_app_environment" "main" {
  name                       = "cae-${local.prefix}"
  resource_group_name        = azurerm_resource_group.main.name
  location                   = azurerm_resource_group.main.location
  log_analytics_workspace_id = azurerm_log_analytics_workspace.main.id
  tags                       = local.default_tags
}

# ── Container App: API (FastAPI) ─────────────────────────────────────────────

resource "azurerm_container_app" "api" {
  name                         = "ca-${local.prefix}-api"
  resource_group_name          = azurerm_resource_group.main.name
  container_app_environment_id = azurerm_container_app_environment.main.id
  revision_mode                = "Single"
  tags                         = local.default_tags

  identity {
    type = "SystemAssigned"
  }

  registry {
    server               = azurerm_container_registry.main.login_server
    username             = azurerm_container_registry.main.admin_username
    password_secret_name = "acr-password"
  }

  secret {
    name  = "acr-password"
    value = azurerm_container_registry.main.admin_password
  }

  secret {
    name  = "speech-key"
    value = azurerm_cognitive_account.ai_services.primary_access_key
  }

  template {
    min_replicas = 0
    max_replicas = 3

    container {
      name   = "api"
      image  = var.api_container_image != "" ? var.api_container_image : "${azurerm_container_registry.main.login_server}/live-agent-health:latest"
      cpu    = var.api_cpu
      memory = var.api_memory

      env {
        name  = "AZURE_AI_FOUNDRY_ENDPOINT"
        value = "${azapi_resource.ai_project.output.properties.discoveryUrl != null ? replace(azapi_resource.ai_project.output.properties.discoveryUrl, "/discovery", "") : "https://${azurerm_cognitive_account.ai_services.custom_subdomain_name}.services.ai.azure.com/api/projects/${azapi_resource.ai_project.name}"}"
      }

      env {
        name  = "AZURE_OPENAI_DEPLOYMENT"
        value = azurerm_cognitive_deployment.llm.name
      }

      env {
        name        = "AZURE_SPEECH_KEY"
        secret_name = "speech-key"
      }

      env {
        name  = "AZURE_SPEECH_ENDPOINT"
        value = "https://${azurerm_cognitive_account.ai_services.custom_subdomain_name}.cognitiveservices.azure.com"
      }

      env {
        name  = "AZURE_SPEECH_REGION"
        value = var.location
      }

      env {
        name  = "APP_ENV"
        value = var.environment == "prd" ? "production" : "development"
      }

      env {
        name  = "LOG_LEVEL"
        value = var.environment == "prd" ? "WARNING" : "INFO"
      }
    }
  }

  ingress {
    external_enabled = true
    target_port      = 8000
    transport        = "auto"

    traffic_weight {
      percentage      = 100
      latest_revision = true
    }
  }
}

# ── Container App: UI (Streamlit) ────────────────────────────────────────────

resource "azurerm_container_app" "ui" {
  name                         = "ca-${local.prefix}-ui"
  resource_group_name          = azurerm_resource_group.main.name
  container_app_environment_id = azurerm_container_app_environment.main.id
  revision_mode                = "Single"
  tags                         = local.default_tags

  registry {
    server               = azurerm_container_registry.main.login_server
    username             = azurerm_container_registry.main.admin_username
    password_secret_name = "acr-password"
  }

  secret {
    name  = "acr-password"
    value = azurerm_container_registry.main.admin_password
  }

  template {
    min_replicas = 0
    max_replicas = 2

    container {
      name   = "ui"
      image  = var.api_container_image != "" ? var.api_container_image : "${azurerm_container_registry.main.login_server}/live-agent-health:latest"
      cpu    = var.ui_cpu
      memory = var.ui_memory

      command = [
        "streamlit", "run", "src/ui/app.py",
        "--server.port", "8501",
        "--server.address", "0.0.0.0",
      ]

      env {
        name  = "API_URL"
        value = "https://${azurerm_container_app.api.ingress[0].fqdn}"
      }
    }
  }

  ingress {
    external_enabled = true
    target_port      = 8501
    transport        = "auto"

    traffic_weight {
      percentage      = 100
      latest_revision = true
    }
  }
}

# ── RBAC: Container App API → AI Services (Cognitive Services User) ──────────
# Permite que a API use DefaultAzureCredential (Managed Identity) para
# acessar o AI Foundry sem API key.

resource "azurerm_role_assignment" "api_to_ai_services" {
  scope                = azurerm_cognitive_account.ai_services.id
  role_definition_name = "Cognitive Services OpenAI User"
  principal_id         = azurerm_container_app.api.identity[0].principal_id
}

resource "azurerm_role_assignment" "api_to_ai_project" {
  scope                = azapi_resource.ai_project.id
  role_definition_name = "Azure AI Developer"
  principal_id         = azurerm_container_app.api.identity[0].principal_id
}
