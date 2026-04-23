# ============================================================================
# main.tf — Recursos base (Resource Group, Key Vault, Storage, Log Analytics)
# ============================================================================

locals {
  prefix = "${var.project_name}-${var.environment}"
  default_tags = merge(var.tags, {
    project     = "live-agent-health"
    environment = var.environment
    managed_by  = "terraform"
  })
}

data "azurerm_client_config" "current" {}

# ── Resource Group ───────────────────────────────────────────────────────────

resource "azurerm_resource_group" "main" {
  name     = "rg-${local.prefix}"
  location = var.location
  tags     = local.default_tags
}

# ── Storage Account (requerido pelo AI Hub) ──────────────────────────────────

resource "azurerm_storage_account" "main" {
  name                     = "st${var.project_name}${var.environment}"
  resource_group_name      = azurerm_resource_group.main.name
  location                 = azurerm_resource_group.main.location
  account_tier             = "Standard"
  account_replication_type = "LRS"
  min_tls_version          = "TLS1_2"
  tags                     = local.default_tags
}

# ── Key Vault (requerido pelo AI Hub) ────────────────────────────────────────

resource "azurerm_key_vault" "main" {
  name                     = "kv-${local.prefix}"
  resource_group_name      = azurerm_resource_group.main.name
  location                 = azurerm_resource_group.main.location
  tenant_id                = data.azurerm_client_config.current.tenant_id
  sku_name                 = "standard"
  purge_protection_enabled = false

  tags = local.default_tags
}

# ── Log Analytics Workspace (requerido pelo Container Apps) ──────────────────

resource "azurerm_log_analytics_workspace" "main" {
  name                = "log-${local.prefix}"
  resource_group_name = azurerm_resource_group.main.name
  location            = azurerm_resource_group.main.location
  sku                 = "PerGB2018"
  retention_in_days   = 30
  tags                = local.default_tags
}

# ── Application Insights (observabilidade) ───────────────────────────────────

resource "azurerm_application_insights" "main" {
  name                = "appi-${local.prefix}"
  resource_group_name = azurerm_resource_group.main.name
  location            = azurerm_resource_group.main.location
  workspace_id        = azurerm_log_analytics_workspace.main.id
  application_type    = "web"
  tags                = local.default_tags
}
