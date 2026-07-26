-- Staging: marketplace partners.
with source as (
    select * from {{ source('olist', 'sellers') }}
),

renamed as (
    select
        seller_id,
        seller_city,
        upper(seller_state) as seller_state
    from source
)

select * from renamed
