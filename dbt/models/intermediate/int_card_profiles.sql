-- Grain : une ligne par carte.
-- Profil du porteur de la carte, d'après sa transaction la plus récente.

with transactions as (

    select * from {{ ref('stg_transactions') }}

),

latest as (

    select distinct on (card_id)
        card_id,
        gender,
        birth_date,
        job,
        city,
        state,
        zip_code,
        city_population,
        customer_lat,
        customer_long
    from transactions
    order by card_id, transaction_at desc

),

activity as (

    select
        card_id,
        min(transaction_at) as first_seen_at,
        max(transaction_at) as last_seen_at
    from transactions
    group by card_id

)

select
    latest.*,
    activity.first_seen_at,
    activity.last_seen_at
from latest
inner join activity using (card_id)
