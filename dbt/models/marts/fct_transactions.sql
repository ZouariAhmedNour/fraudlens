-- Grain : une ligne par transaction.

{{
    config(
        materialized='incremental',
        unique_key='transaction_id',
        incremental_strategy='delete+insert'
    )
}}

with transactions as (

    select * from {{ ref('stg_transactions') }}

    {% if is_incremental() %}
    where loaded_at > (select coalesce(max(loaded_at), '1900-01-01') from {{ this }})
    {% endif %}

)

select
    transaction_id,
    card_id,
    md5(merchant_name)                         as merchant_id,
    category,
    category like '%\_net'                     as is_online,
    amount,
    transaction_at,
    transaction_date,
    extract(hour from transaction_at)::int     as transaction_hour,
    is_fraud,
    loaded_at
from transactions
