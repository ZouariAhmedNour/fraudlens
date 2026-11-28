# Architecture FraudLens

```mermaid
flowchart LR
  subgraph Batch
    CSV[CSV Sparkov] --> GCS[(GCS raw)] --> BQR[(BigQuery raw)]
  end
  subgraph Streaming
    P[Producer replay] --> K{{Kafka}} --> C[Consumer] --> BQR
  end
  BQR --> DBT[dbt staging → marts] --> EL[Elementary]
  DBT --> SP[PySpark features] --> XGB[XGBoost + MLflow]
  XGB --> API[FastAPI /score]
  C --> API --> AL[(Alertes)]
  AL --> RAG[RAG LangChain + ChromaDB] --> EXP[Explication]
  AF[Airflow] -.orchestre.-> GCS & DBT & SP & XGB
```


## Flux batch

L'historique des transactions (année 2019 du dataset Sparkov) est converti de
CSV en Parquet, puis déposé dans un bucket GCS, partitionné par jour
(`dt=YYYY-MM-DD`). Un load job le charge ensuite dans une table BigQuery
partitionnée par date et clusterisée par numéro de carte. Chaque chargement
est idempotent : relancer un même jour remplace sa partition, sans doublons.
dbt transforme ensuite ces données brutes en couches successives
(staging → intermediate → marts), avec des tests à chaque étape. Elementary
surveille le volume, la fraîcheur et la distribution des données pour
détecter les anomalies.

## Flux streaming

Pour simuler l'arrivée continue des paiements, un producer rejoue les
transactions de l'année 2020 dans un topic Kafka, avec le numéro de carte comme
clé, ce qui garantit l'ordre des transactions d'une même carte. Un consumer
valide chaque message : les messages invalides partent dans une dead-letter
queue, les autres sont écrits dans BigQuery par micro-batchs. Les offsets ne
sont validés qu'après l'écriture (garantie *at-least-once*). Chaque
transaction est aussi envoyée à l'API de scoring.

## Flux ML

Un job PySpark calcule des features par carte à partir des marts dbt : nombre
de transactions sur 1 h, 24 h et 7 jours, écart du montant à la moyenne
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

Airflow planifie le pipeline quotidien (ingestion → dbt → Elementary →
features) et le réentraînement hebdomadaire. Terraform décrit toute
l'infrastructure GCP (buckets, datasets, comptes de service, alerte budget).
GitHub Actions vérifie chaque PR (lint, tests, dbt, Terraform) et déploie
l'API sur Cloud Run.

## Décisions d'architecture

- [ADR-001 : GCP et BigQuery comme entrepôt de données](adr/001-gcp-bigquery.md)
- [ADR-002 : Kafka et Airflow en local sous Docker](adr/002-local-kafka-airflow.md)
- [ADR-003 : Dataset Sparkov](adr/003-dataset-sparkov.md)
