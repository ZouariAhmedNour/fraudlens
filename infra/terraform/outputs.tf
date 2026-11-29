output "buckets" {
  description = "Buckets créés"
  value       = [aws_s3_bucket.raw.bucket, aws_s3_bucket.artifacts.bucket]
}

output "schemas" {
  description = "Schémas de l'entrepôt"
  value       = sort([for s in postgresql_schema.this : s.name])
}

output "role_passwords" {
  description = "Mots de passe des rôles techniques"
  value       = { for name, pwd in random_password.role : name => pwd.result }
  sensitive   = true
}
