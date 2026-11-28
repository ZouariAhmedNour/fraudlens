# ADR-002 : Kafka et Airflow en local sous Docker

- Statut : accepté
- Date : 2026-11-28

## Contexte

FraudLens a besoin d'un bus de messages pour le flux temps réel et d'un
orchestrateur pour planifier le pipeline. Les versions managées existent sur
GCP et chez des partenaires, mais elles facturent des ressources allumées en
permanence, alors que le projet tourne quelques heures par semaine sur un
budget quasi nul.

## Décision

Faire tourner Kafka (mode KRaft, sans ZooKeeper) et Airflow en conteneurs
Docker, via Docker Compose, sur la machine de développement. Seuls les services
de données (GCS, BigQuery) et l'API (Cloud Run) sont dans le cloud.

## Alternatives considérées

- **Confluent Cloud (Kafka managé)** : aucune maintenance, mais facturation au
  débit et à la rétention ; l'offre gratuite est limitée dans le temps.
- **Google Pub/Sub** : serverless et bon marché, mais ce n'est pas Kafka :
  pas de partitions ni d'offsets contrôlés par le consumer, alors que ce sont
  précisément les concepts que le projet veut maîtriser.
- **Cloud Composer (Airflow managé)** : un environnement coûte plusieurs
  centaines d'euros par mois, même sans DAG en cours d'exécution.

## Conséquences

### Positives
- Coût nul pour le streaming et l'orchestration.
- Contrôle total de la configuration : partitions, consumer groups, retries,
  backfills ; idéal pour comprendre le fonctionnement interne.
- Environnement reproductible en une commande (`docker compose up`), aussi
  utilisable en CI avec Testcontainers.

### Négatives
- Pas « production-ready » tel quel : un seul broker Kafka (pas de réplication),
  Airflow sans haute disponibilité, rien ne tourne quand la machine est éteinte.
- Ressources locales sollicitées (RAM) quand toute la stack tourne.
- Une mise en production demanderait de migrer vers des services managés ou
  vers Kubernetes ; les DAGs et le code des producers/consumers resteraient
  identiques.
