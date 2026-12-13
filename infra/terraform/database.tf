locals {
  schemas = toset(["raw", "staging", "marts", "ml", "elementary"])
  roles   = toset(["ingestion", "dbt", "api"])

  # Droits sur les schémas : USAGE = voir le schéma, CREATE = y créer des tables
  schema_grants = {
    ingestion_raw  = { role = "ingestion", schema = "raw", privileges = ["USAGE", "CREATE"] }
    dbt_raw        = { role = "dbt", schema = "raw", privileges = ["USAGE"] }
    dbt_staging    = { role = "dbt", schema = "staging", privileges = ["USAGE", "CREATE"] }
    dbt_marts      = { role = "dbt", schema = "marts", privileges = ["USAGE", "CREATE"] }
    dbt_ml         = { role = "dbt", schema = "ml", privileges = ["USAGE", "CREATE"] }
    api_marts      = { role = "api", schema = "marts", privileges = ["USAGE"] }
    api_ml         = { role = "api", schema = "ml", privileges = ["USAGE"] }
    dbt_elementary = { role = "dbt", schema = "elementary", privileges = ["USAGE", "CREATE"] }
  }

  # Droits de lecture sur les tables créées par un autre rôle (owner)
  read_grants = {
    dbt_raw   = { role = "dbt", schema = "raw", owner = "ingestion" }
    api_marts = { role = "api", schema = "marts", owner = "dbt" }
    api_ml    = { role = "api", schema = "ml", owner = "dbt" }
  }
}

# Les 4 schémas de l'entrepôt
resource "postgresql_schema" "this" {
  for_each = local.schemas
  name     = each.key
  database = var.pg_database
}

# Un mot de passe aléatoire par rôle
resource "random_password" "role" {
  for_each = local.roles
  length   = 24
  special  = false
}

# Les rôles (comptes techniques)
resource "postgresql_role" "this" {
  for_each = local.roles
  name     = each.key
  login    = true
  password = random_password.role[each.key].result
}

# Droits sur les schémas
resource "postgresql_grant" "schema" {
  for_each    = local.schema_grants
  database    = var.pg_database
  role        = postgresql_role.this[each.value.role].name
  schema      = postgresql_schema.this[each.value.schema].name
  object_type = "schema"
  privileges  = each.value.privileges
}

# Lecture des tables qui existent déjà
resource "postgresql_grant" "read_existing" {
  for_each    = local.read_grants
  database    = var.pg_database
  role        = postgresql_role.this[each.value.role].name
  schema      = postgresql_schema.this[each.value.schema].name
  object_type = "table"
  privileges  = ["SELECT"]
}

# Lecture des tables qui seront créées plus tard
resource "postgresql_default_privileges" "read_future" {
  for_each    = local.read_grants
  database    = var.pg_database
  role        = postgresql_role.this[each.value.role].name
  schema      = postgresql_schema.this[each.value.schema].name
  owner       = postgresql_role.this[each.value.owner].name
  object_type = "table"
  privileges  = ["SELECT"]
}
