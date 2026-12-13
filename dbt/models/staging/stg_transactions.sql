with source as (

    select * from {{ source('raw', 'transactions') }}

),

cleaned as (

    select
        -- identifiants
        trans_num                              as transaction_id,
        md5(cc_num::text)                      as card_id,

        -- quand
        trans_date_trans_time                  as transaction_at,
        trans_date                             as transaction_date,

        -- quoi
        regexp_replace(merchant, '^fraud_', '') as merchant_name,
        category,
        amt                                    as amount,

        -- client (sans nom, prénom ni adresse)
        gender,
        dob                                    as birth_date,
        job,
        city,
        state,
        zip                                    as zip_code,
        city_pop                               as city_population,
        lat                                    as customer_lat,
        long                                   as customer_long,

        -- marchand
        merch_lat                              as merchant_lat,
        merch_long                             as merchant_long,

        -- cible
        is_fraud = 1                           as is_fraud,

        -- technique
        loaded_at

    from source

)

select * from cleaned
