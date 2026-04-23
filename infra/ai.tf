# ============================================================================
# ai.tf — Azure AI Services + AI Hub + AI Project + Model Deployment
# ============================================================================
# Provisiona os serviços de IA usados pelo Microsoft Agent Framework:
#   - AI Services (Cognitive Services multi-serviço: Speech + inferência LLM)
#   - AI Hub (workspace raiz no AI Foundry)
#   - AI Project (projeto vinculado ao Hub)
#   - Model Deployment (deployment do LLM no projeto)
# ============================================================================

# ── AI Services (conta multi-serviço: Speech + OpenAI) ───────────────────────
# Essa conta unificada fornece:
#   - Endpoint de Speech (STT/TTS) via *.cognitiveservices.azure.com
#   - Endpoint de inferência LLM via AI Foundry connection
#
# Custom domain é habilitado para uso com SDK (necessário para Speech SDK).

resource "azurerm_cognitive_account" "ai_services" {
  name                  = "ais-${local.prefix}"
  resource_group_name   = azurerm_resource_group.main.name
  location              = azurerm_resource_group.main.location
  kind                  = "AIServices"
  sku_name              = "S0"
  custom_subdomain_name = "ais-${local.prefix}"

  identity {
    type = "SystemAssigned"
  }

  tags = local.default_tags
}

# ── AI Hub (workspace raiz do AI Foundry) ────────────────────────────────────
# O AI Hub gerencia conexões, compute e políticas de segurança.
# Usa azapi porque o azurerm ainda não suporta kind = "Hub" nativamente.

resource "azapi_resource" "ai_hub" {
  type      = "Microsoft.MachineLearningServices/workspaces@2024-10-01"
  name      = "hub-${local.prefix}"
  location  = azurerm_resource_group.main.location
  parent_id = azurerm_resource_group.main.id

  identity {
    type = "SystemAssigned"
  }

  body = {
    kind = "Hub"
    properties = {
      friendlyName  = "AI Hub – Live Agent Health (${var.environment})"
      description   = "Hub de IA para o projeto Live Agent Health"
      storageAccount = azurerm_storage_account.main.id
      keyVault       = azurerm_key_vault.main.id
    }
    sku = {
      name = "Basic"
      tier = "Basic"
    }
  }

  tags = local.default_tags
}

# ── Conexão AI Services → Hub ────────────────────────────────────────────────
# Conecta a conta AI Services ao Hub para que projetos tenham acesso ao LLM e Speech.

resource "azapi_resource" "hub_connection" {
  type      = "Microsoft.MachineLearningServices/workspaces/connections@2024-10-01"
  name      = "ais-connection"
  parent_id = azapi_resource.ai_hub.id

  body = {
    properties = {
      category      = "AIServices"
      target        = azurerm_cognitive_account.ai_services.endpoint
      authType      = "AAD"
      isSharedToAll = true
      metadata = {
        ApiType    = "Azure"
        ResourceId = azurerm_cognitive_account.ai_services.id
      }
    }
  }
}

# ── AI Project (projeto no AI Foundry) ───────────────────────────────────────
# O projeto é onde o Agent Framework se conecta. Cada projeto herda
# as conexões do Hub (AI Services, Speech, etc.).

resource "azapi_resource" "ai_project" {
  type      = "Microsoft.MachineLearningServices/workspaces@2024-10-01"
  name      = "proj-${local.prefix}"
  location  = azurerm_resource_group.main.location
  parent_id = azurerm_resource_group.main.id

  identity {
    type = "SystemAssigned"
  }

  body = {
    kind = "Project"
    properties = {
      friendlyName = "Live Agent Health (${var.environment})"
      description  = "Agente de triagem de saúde com Microsoft Agent Framework"
      hubResourceId = azapi_resource.ai_hub.id
    }
  }

  tags = local.default_tags
}

# ── Model Deployment (LLM no AI Services) ────────────────────────────────────
# Deploya o modelo no AI Services (acessível via Foundry Project endpoint).

resource "azurerm_cognitive_deployment" "llm" {
  name                 = var.ai_model_name
  cognitive_account_id = azurerm_cognitive_account.ai_services.id

  model {
    format  = "OpenAI"
    name    = var.ai_model_name
    version = var.ai_model_version
  }

  sku {
    name     = "GlobalStandard"
    capacity = var.ai_model_sku_capacity
  }
}
