variable "s3_endpoint" {
  description = "Adresse de l'API S3 (SeaweedFS)"
  type        = string
  default     = "http://localhost:8333"
}

variable "pg_host" {
  description = "Hôte PostgreSQL"
  type        = string
  default     = "localhost"
}

variable "pg_port" {
  description = "Port PostgreSQL exposé sur la machine"
  type        = number
  default     = 5433
}

variable "pg_database" {
  description = "Base de données de l'entrepôt"
  type        = string
  default     = "fraudlens"
}

variable "pg_admin_user" {
  description = "Utilisateur administrateur PostgreSQL"
  type        = string
}

variable "pg_admin_password" {
  description = "Mot de passe administrateur PostgreSQL"
  type        = string
  sensitive   = true
}
