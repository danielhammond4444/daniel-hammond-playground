-- Staging: order-to-seller bridge. An order may span multiple sellers.
with source as (
    select * from {{ source('olist', 'order_items') }}
),

renamed as (
    select
        order_id,
        seller_id,
        cast(price as numeric)         as item_price,
        cast(freight_value as numeric) as freight_value
    from source
)

select * from renamed
