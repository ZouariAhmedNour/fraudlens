# ADR-003 : Dataset Sparkov pour les transactions

- Statut : accepté
- Date : 2026-11-28

## Contexte

Il n'existe pas de données bancaires réelles publiques, pour des raisons de
confidentialité. FraudLens a besoin d'un dataset qui permette du feature
engineering métier (comportement d'une carte dans le temps, géographie,
marchands) et des alertes explicables à un analyste.

## Décision

Utiliser le dataset Sparkov « Credit Card Transactions Fraud Detection »
(Kaggle) : environ 1,8 million de transactions synthétiques sur 2019–2020, avec
horodatage, numéro de carte, marchand, catégorie, montant, coordonnées du client
et du marchand, date de naissance et label de fraude. L'année 2019 sert
d'historique batch, l'année 2020 est rejouée en streaming.

## Alternatives considérées

- **Credit Card Fraud Detection (ULB, Kaggle)** : données réelles, mais les
  colonnes V1 à V28 sont anonymisées par PCA. Elles n'ont aucune signification
  métier : impossible de calculer des features comme la vitesse des
  transactions ou la distance, et impossible d'expliquer une alerte à un
  analyste. Le jeu ne couvre en outre que deux jours.
- **PaySim** : transactions mobiles synthétiques, sans marchands ni
  géographie ; peu adapté au paiement par carte.
- **IEEE-CIS Fraud Detection** : riche, mais avec de nombreuses colonnes
  anonymisées et des conditions d'utilisation restrictives.

## Conséquences

### Positives
- Colonnes interprétables : features métier possibles et explications
  compréhensibles par le RAG.
- Deux années de données : split temporel et simulation du streaming réalistes.
- Volume suffisant pour justifier PySpark et le partitionnement BigQuery.

### Négatives
- Données synthétiques : les motifs de fraude sont plus réguliers et plus
  faciles à détecter que dans la réalité. Les métriques obtenues ne sont donc
  pas transposables telles quelles à un contexte bancaire réel.
- Un faible taux de fraude (environ 0,5 %) impose des métriques adaptées
  (PR-AUC, recall à précision fixée) plutôt que l'accuracy.
