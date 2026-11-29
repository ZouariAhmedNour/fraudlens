provider "aws" {
  region = "us-east-1"

  endpoints {
    s3 = var.s3_endpoint
  }

  s3_use_path_style           = true
  skip_credentials_validation = true
  skip_requesting_account_id  = true
  skip_metadata_api_check     = true
  skip_region_validation      = true
}

provider "postgresql" {
  host     = var.pg_host
  port     = var.pg_port
  database = var.pg_database
  username = var.pg_admin_user
  password = var.pg_admin_password
  sslmode  = "disable"
}
