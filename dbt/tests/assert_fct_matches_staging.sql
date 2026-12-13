-- La table de faits doit contenir exactement autant de lignes que la staging :
-- aucune transaction perdue, aucune dupliquée.

with staging as (
    select count(*) as staging_rows from {{ ref('stg_transactions') }}
),

fact as (
    select count(*) as fact_rows from {{ ref('fct_transactions') }}
)

select staging_rows, fact_rows
from staging
cross join fact
where staging_rows <> fact_rows
