-- Grain : une ligne par carte.

select * from {{ ref('int_card_profiles') }}
