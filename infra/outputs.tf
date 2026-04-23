# ============================================================================
# outputs.tf — Valores de saída
# ============================================================================
# Exibe URLs e valores úteis após o terraform apply.
# Use: terraform output -raw api_url
# ============================================================================

# ── URLs da aplicação ────────────────────────────────────────────────────────

output "api_url" {
  description = "URL pública da API (FastAPI)."
  value       = "https://${azurerm_container_app.api.ingress[0].fqdn}"
}

output "ui_url" {
  description = "URL pública da UI (Streamlit)."
  value       = "https://${azurerm_container_app.ui.ingress[0].fqdn}"
}

output "swagger_url" {
  description = "URL do Swagger (documentação interativa da API)."
  value       = "https://${azurerm_container_app.api.ingress[0].fqdn}/docs"
}

# ── AI / LLM ────────────────────────────────────────────────────────────────

output "ai_foundry_endpoint" {
  description = "Endpoint do projeto AI Foundry (usar no AZURE_AI_FOUNDRY_ENDPOINT)."
  value       = "https://${azurerm_cognitive_account.ai_services.custom_subdomain_name}.services.ai.azure.com/api/projects/${azapi_resource.ai_project.name}"
}

output "ai_deployment_name" {
  description = "Nome do deployment do modelo LLM (usar no AZURE_OPENAI_DEPLOYMENT)."
  value       = azurerm_cognitive_deployment.llm.name
}

output "speech_endpoint" {
  description = "Endpoint do Speech Service (usar no AZURE_SPEECH_ENDPOINT)."
  value       = "https://${azurerm_cognitive_account.ai_services.custom_subdomain_name}.cognitiveservices.azure.com"
}

output "speech_region" {
  description = "Região do Speech Service (usar no AZURE_SPEECH_REGION)."
  value       = var.location
}

# ── Infra ────────────────────────────────────────────────────────────────────

output "resource_group_name" {
  description = "Nome do Resource Group."
  value       = azurerm_resource_group.main.name
}

output "acr_login_server" {
  description = "URL do Azure Container Registry (para docker push)."
  value       = azurerm_container_registry.main.login_server
}

output "acr_admin_username" {
  description = "Usuário admin do ACR."
  value       = azurerm_container_registry.main.admin_username
}
