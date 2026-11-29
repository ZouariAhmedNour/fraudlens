# FraudLens

Plateforme data & ML de détection de fraude sur des transactions par carte :
ingestion batch et streaming, transformations dbt, scoring XGBoost et RAG
d'investigation. Voir [l'architecture](docs/architecture.md).

## Démarrage

Prérequis : Docker Desktop, uv, make, Terraform.

```bash
cp .env.example .env   # puis remplir les mots de passe
make install           # dépendances Python
make up                # PostgreSQL + SeaweedFS
make bootstrap         # crée le bucket du state Terraform
make s3-ls             # vérifie les buckets
make tf-init           # une seule fois : providers + backend Terraform
make tf-apply          # crée buckets, schémas et rôles
```

## Infrastructure (Terraform)

Terraform configure le contenu de la plateforme : buckets SeaweedFS
(`raw`, `artifacts`), schémas PostgreSQL (`raw`, `staging`, `marts`, `ml`) et
rôles techniques à droits minimaux (`ingestion`, `dbt`, `api`). Le state est
stocké dans le bucket `tfstate`.

```bash
make tf-init     # une seule fois : providers + backend
make tf-plan     # afficher les changements
make tf-apply    # appliquer
make tf-output   # mots de passe des rôles (secret, ne pas partager)
```

**Limite connue** : SeaweedFS ne permet pas de créer des identités S3 via
Terraform ; une seule identité S3 est utilisée. Le moindre privilège est
appliqué côté PostgreSQL.

## Commandes utiles

| Commande | Rôle |
|---|---|
| `make lint` / `make test` | Qualité du code et tests |
| `make up` / `make down` | Démarrer / arrêter la plateforme (les données sont conservées) |
| `make ps` / `make logs` | État et journaux des conteneurs |
| `make bootstrap` | Crée le bucket `tfstate` (idempotent) |
| `make tf-plan` / `make tf-apply` | Prévisualiser / appliquer l'infrastructure |
