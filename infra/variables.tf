# ============================================================================
# variables.tf — Variáveis de entrada
# ============================================================================

# ── Gerais ───────────────────────────────────────────────────────────────────

variable "subscription_id" {
  description = "ID da assinatura Azure."
  type        = string
}

variable "project_name" {
  description = "Nome curto do projeto (usado como prefixo nos recursos)."
  type        = string
  default     = "lah"

  validation {
    condition     = can(regex("^[a-z][a-z0-9]{2,7}$", var.project_name))
    error_message = "project_name deve ter 3-8 caracteres, apenas letras minúsculas e números, começando com letra."
  }
}

variable "environment" {
  description = "Ambiente: dev, stg ou prd."
  type        = string
  default     = "dev"

  validation {
    condition     = contains(["dev", "stg", "prd"], var.environment)
    error_message = "environment deve ser dev, stg ou prd."
  }
}

variable "location" {
  description = "Região Azure para os recursos."
  type        = string
  default     = "eastus2"
}

variable "tags" {
  description = "Tags padrão aplicadas a todos os recursos."
  type        = map(string)
  default     = {}
}

# ── AI / LLM ────────────────────────────────────────────────────────────────

variable "ai_model_name" {
  description = "Nome do modelo a ser deployado no AI Foundry (ex: gpt-4o, gpt-4o-mini)."
  type        = string
  default     = "gpt-4o"
}

variable "ai_model_version" {
  description = "Versão do modelo."
  type        = string
  default     = "2024-11-20"
}

variable "ai_model_sku_capacity" {
  description = "Capacidade do deployment (milhares de tokens por minuto)."
  type        = number
  default     = 10
}

# ── Container Apps ───────────────────────────────────────────────────────────

variable "api_container_image" {
  description = "Imagem Docker da API (ex: myacr.azurecr.io/live-agent-health:latest)."
  type        = string
  default     = ""
}

variable "api_cpu" {
  description = "vCPUs alocadas ao container da API."
  type        = number
  default     = 0.5
}

variable "api_memory" {
  description = "Memória (Gi) alocada ao container da API."
  type        = string
  default     = "1Gi"
}

variable "ui_cpu" {
  description = "vCPUs alocadas ao container da UI."
  type        = number
  default     = 0.25
}

variable "ui_memory" {
  description = "Memória (Gi) alocada ao container da UI."
  type        = string
  default     = "0.5Gi"
}
