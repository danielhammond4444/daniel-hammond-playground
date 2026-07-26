-- ============================================================================
-- Partner satisfaction, defined once, correctly.
--
-- THE BUG THIS MODEL EXISTS TO PREVENT
-- The original partner-satisfaction metric averaged review scores over *every*
-- order attributed to a seller -- including canceled and unavailable orders.
-- Those orders were never fulfilled, but customers still occasionally left
-- (typically low) reviews. The result: a seller's "satisfaction" was dragged
-- down by orders they never had a chance to deliver, the denominator drifted
-- with cancellation rate, and two teams reported different numbers for the
-- same partner.
--
-- THE DEFINITION (the contract)
--   Grain:        one row per (seller_id, month)
--   Numerator:    sum of review scores for DELIVERED orders only
--   Denominator:  count of DELIVERED orders that have a review
--   Attribution:  an order is attributed to every seller with a line item on
--                 it (marketplace orders can span sellers); an order reviewed
--                 once contributes that score to each participating seller.
--
-- The `is_delivered` filter below is the single line that fixes the bug. The
-- marts-layer contract tests assert it can never silently regress.
-- ============================================================================

with delivered_orders as (
    select order_id, date_trunc(purchased_at, month) as order_month
    from {{ ref('stg_orders') }}
    where is_delivered            -- <-- the denominator invariant, in one place
),

order_sellers as (
    select distinct order_id, seller_id
    from {{ ref('stg_order_items') }}
),

reviews as (
    select order_id, review_score
    from {{ ref('stg_order_reviews') }}
),

joined as (
    select
        os.seller_id,
        do.order_month,
        r.review_score
    from delivered_orders  do
    join order_sellers     os using (order_id)
    join reviews           r  using (order_id)
)

select
    seller_id,
    order_month,
    count(*)                                as reviewed_delivered_orders,
    avg(review_score)                       as avg_review_score,
    countif(review_score >= 4)              as promoter_reviews,
    safe_divide(countif(review_score >= 4), count(*)) as promoter_rate
from joined
group by seller_id, order_month
