-- Grain : une ligne par marchand.

with transactions as (

    select * from {{ ref('stg_transactions') }}

)

select
    md5(merchant_name)                                  as merchant_id,
    merchant_name,
    mode() within group (order by category)             as primary_category,
    min(transaction_at)                                 as first_seen_at,
    count(*)                                            as transaction_count
from transactions
group by merchant_name
