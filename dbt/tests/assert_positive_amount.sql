-- Un montant doit être strictement positif.
-- Chaque ligne renvoyée par cette requête est une erreur.
select
    transaction_id,
    amount
from {{ ref('stg_transactions') }}
where amount <= 0
