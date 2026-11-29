# FraudLens

Plateforme data & ML de détection de fraude sur des transactions par carte :
ingestion batch et streaming, transformations dbt, scoring XGBoost et RAG
d'investigation. Voir [l'architecture](docs/architecture.md).

## Démarrage

Prérequis : Docker Desktop, uv, make.

```bash
cp .env.example .env   # puis remplir les mots de passe
make install           # dépendances Python
make up                # PostgreSQL + SeaweedFS
make bootstrap         # crée le bucket du state Terraform
make s3-ls             # vérifie les buckets
```

## Commandes utiles

| Commande | Rôle |
|---|---|
| `make lint` / `make test` | Qualité du code et tests |
| `make up` / `make down` | Démarrer / arrêter la plateforme (les données sont conservées) |
| `make ps` / `make logs` | État et journaux des conteneurs |
