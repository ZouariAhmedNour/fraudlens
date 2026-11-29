# ADR-001 : GCP et BigQuery comme entrepôt de données

- Statut : remplacé par [ADR-004](004-local-platform.md)
- Date : 2026-11-28

## Contexte
FraudLens doit stocker et transformer environ 1,8 million de transactions,
avec des requêtes analytiques (agrégations par carte, par jour) et un
outillage ELT (dbt). Le budget est quasi nul.

## Décision
Utiliser Google Cloud : GCS pour les fichiers bruts, BigQuery comme entrepôt.

## Alternatives considérées
- PostgreSQL local : simple et gratuit, mais ce n'est pas un entrepôt colonnaire,
  et il ne démontre pas de compétence cloud.
- Snowflake : très bon entrepôt, mais l'essai est limité dans le temps et il
  n'y a pas de stockage objet intégré.
- AWS (S3 + Redshift) : Redshift est plus coûteux et plus complexe à provisionner.

## Conséquences
+ Serverless : aucun serveur à gérer ; facturation aux octets scannés.
+ Intégrations natives avec dbt, Terraform et la CI.
- Il faut maîtriser les coûts : partitionnement, clustering, alerte budget.
- Dépendance à un fournisseur (vendor lock-in), atténuée par dbt et Terraform.
