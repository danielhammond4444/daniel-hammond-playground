-- Staging: one review per order. Scores outside 1-5 are data errors and are
-- surfaced by a test rather than silently coerced.
with source as (
    select * from {{ source('olist', 'order_reviews') }}
),

renamed as (
    select
        review_id,
        order_id,
        cast(review_score as int64)              as review_score,
        cast(review_creation_date as timestamp)  as reviewed_at
    from source
)

select * from renamed
