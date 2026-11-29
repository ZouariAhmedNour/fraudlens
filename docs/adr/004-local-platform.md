# ADR-004 : Plateforme locale (SeaweedFS + PostgreSQL) au lieu de GCP

- Statut : accepté
- Date : 2026-11-29
- Remplace : [ADR-001](001-gcp-bigquery.md)

## Contexte

L'ADR-001 prévoyait GCS et BigQuery. L'activation de la facturation GCP exige
une carte bancaire, indisponible. Le BigQuery Sandbox, gratuit et sans carte,
ne propose ni stockage de fichiers (GCS), ni instructions DML (INSERT, UPDATE,
MERGE), ni streaming, et supprime les tables après 60 jours : il empêche les
modèles dbt incrémentaux et l'écriture du flux temps réel.

## Décision

Faire tourner la plateforme en local avec Docker Compose :
- SeaweedFS, compatible avec l'API S3, comme stockage de fichiers (data lake) ;
- PostgreSQL 16 comme entrepôt, organisé en schémas raw, staging, marts et ml.

Terraform configure le contenu de ces services (buckets, schémas, comptes,
permissions) et stocke son state dans un bucket SeaweedFS.

## Alternatives considérées

- **BigQuery Sandbox** : vrai BigQuery, mais pas de DML ni de streaming, et
  données supprimées après 60 jours.
- **MinIO** : longtemps la référence du stockage S3 auto-hébergé, mais le projet
  open source a été abandonné et ses images Docker supprimées en 2026.
- **DuckDB** : moteur colonnaire très rapide, mais un seul fichier qui supporte
  mal plusieurs écrivains simultanés (consumer Kafka, Airflow, dbt).
- **Autre cloud en essai gratuit** : la même contrainte de carte bancaire s'applique.

## Conséquences

### Positives
- Coût nul, aucune limite de durée, toutes les fonctionnalités disponibles
  (dbt incrémental, Elementary, écritures idempotentes).
- Le code reste portable : l'API S3 de SeaweedFS fonctionne aussi avec AWS S3
  et Google Cloud Storage, et dbt est indépendant de l'entrepôt.

### Négatives
- PostgreSQL est une base orientée lignes (OLTP) : elle convient à quelques
  millions de lignes, mais pas aux volumes d'un vrai entrepôt cloud.
- Pas de démonstration de services cloud managés ; une migration vers GCP
  demanderait de changer les providers Terraform et l'adaptateur dbt.
