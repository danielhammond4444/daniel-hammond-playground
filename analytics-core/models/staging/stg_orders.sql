-- Staging: 1:1 with raw orders, typed and renamed. No business logic here.
with source as (
    select * from {{ source('olist', 'orders') }}
),

renamed as (
    select
        order_id,
        customer_id,
        lower(order_status)                              as order_status,
        cast(order_purchase_timestamp as timestamp)      as purchased_at,
        cast(order_delivered_customer_date as timestamp) as delivered_at,
        -- A single, canonical definition of "delivered" lives here so every
        -- downstream model inherits the same denominator rule.
        (lower(order_status) = 'delivered')              as is_delivered
    from source
)

select * from renamed
