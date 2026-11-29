# Architecture FraudLens

FraudLens est une plateforme data et ML de bout en bout pour détecter la fraude
sur des transactions par carte bancaire : ingestion batch et temps réel,
transformation ELT, scoring par machine learning et explication des alertes
par un RAG. Toute la plateforme tourne en local avec Docker Compose
(voir [ADR-004](adr/004-local-platform.md)).

```mermaid
flowchart LR
  subgraph Batch
    CSV[CSV Sparkov] --> S3[(SeaweedFS raw)] --> PGR[(PostgreSQL raw)]
  end
  subgraph Streaming
    P[Producer replay] --> K{{Kafka}} --> C[Consumer] --> PGR
  end
  PGR --> DBT[dbt staging → marts] --> EL[Elementary]
  DBT --> SP[PySpark features] --> XGB[XGBoost + MLflow]
  XGB --> API[FastAPI /score]
  C --> API --> AL[(Alertes)]
  AL --> RAG[RAG LangChain + ChromaDB] --> EXP[Explication]
  AF[Airflow] -.orchestre.-> S3 & DBT & SP & XGB
```

## Flux batch

L'historique des transactions (année 2019 du dataset Sparkov) est converti de
CSV en Parquet, puis déposé dans un bucket SeaweedFS (stockage compatible S3),
rangé par jour (`dt=YYYY-MM-DD`). Il est ensuite chargé avec `COPY` dans la
table PostgreSQL `raw.transactions`, partitionnée par date et indexée sur le
numéro de carte. Chaque chargement est idempotent : les lignes du jour sont
supprimées puis rechargées dans une seule transaction, sans doublons.
dbt transforme ensuite ces données brutes en couches successives
(staging → intermediate → marts), avec des tests à chaque étape. Elementary
surveille le volume, la fraîcheur et la distribution des données pour
détecter les anomalies.

## Flux streaming

Pour simuler l'arrivée continue des paiements, un producer rejoue les
transactions de l'année 2020 dans un topic Kafka, avec le numéro de carte comme
clé, ce qui garantit l'ordre des transactions d'une même carte. Un consumer
valide chaque message : les messages invalides partent dans une dead-letter
queue, les autres sont écrits dans PostgreSQL par micro-batchs, avec
`INSERT … ON CONFLICT DO NOTHING` pour ignorer les doublons. Les offsets ne
sont validés qu'après l'écriture (garantie *at-least-once*). Chaque
transaction est aussi envoyée à l'API de scoring.

## Flux ML

Un job PySpark lit les marts dbt par JDBC et calcule des features par carte :
nombre de transactions sur 1 h, 24 h et 7 jours, écart du montant à la moyenne
habituelle, temps écoulé depuis la transaction précédente, distance entre le
client et le marchand. Chaque feature n'utilise que le passé de la
transaction, pour éviter toute fuite de données. Un modèle XGBoost est entraîné
sur un découpage temporel ; ses expériences et ses versions sont suivies dans
MLflow. La version promue (alias `champion`) est servie par une API FastAPI
qui renvoie une probabilité de fraude, une décision et les facteurs explicatifs
(SHAP).

## Flux investigation

Quand une transaction dépasse le seuil, une alerte est enregistrée. Pour
l'analyste, un RAG construit avec LangChain rassemble l'alerte, ses facteurs
SHAP, l'historique récent du client et les passages pertinents d'une base de
connaissances (typologies de fraude, procédures d'investigation) indexée dans
ChromaDB. Le LLM rédige une explication en français qui cite ses sources et
n'utilise que ces éléments.

## Orchestration et socle

Docker Compose démarre les services (PostgreSQL, SeaweedFS, puis Kafka et
Airflow). Terraform configure leur contenu : buckets, schémas PostgreSQL
(`raw`, `staging`, `marts`, `ml`) et comptes techniques avec des droits
minimaux ; son state est stocké dans le bucket `tfstate` de SeaweedFS.
Airflow planifie le pipeline quotidien (ingestion → dbt → Elementary →
features) et le réentraînement hebdomadaire. GitHub Actions vérifie chaque PR
(lint, tests, dbt, Terraform, Docker Compose) et déploie l'API sur un
hébergeur gratuit (Render ou Hugging Face Spaces).

## Décisions d'architecture

-
