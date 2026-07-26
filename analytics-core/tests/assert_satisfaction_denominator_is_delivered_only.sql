-- ============================================================================
-- THE CONTRACT TEST THAT WOULD HAVE CAUGHT THE ORIGINAL BUG.
--
-- The partner-satisfaction metric is defined over DELIVERED orders only. This
-- test recomputes the expected reviewed-order count directly from staging,
-- independently of the intermediate model's logic, and asserts the published
-- fact matches it exactly.
--
-- If someone removes the `where is_delivered` filter in
-- int_partner_satisfaction (reintroducing canceled/unavailable orders into the
-- denominator), the fact's counts will exceed the delivered-only expectation
-- and this test returns failing rows -- breaking CI before the wrong number
-- reaches a dashboard.
--
-- A dbt test passes when it returns zero rows.
-- ============================================================================

order_sellers as (
    -- One (order, seller) pair per participating seller, matching the
    -- attribution rule in int_partner_satisfaction.
    select distinct order_id, seller_id
    from {{ ref('stg_order_items') }}
),

expected as (
    -- Independent recomputation: delivered orders, attributed to sellers,
    -- that carry a review. Deliberately does NOT ref the intermediate model.
    select
        os.seller_id,
        date_trunc(o.purchased_at, month) as order_month,
        count(*)                          as expected_reviewed_delivered
    from {{ ref('stg_orders') }} o
    join order_sellers os using (order_id)
    join {{ ref('stg_order_reviews') }} r using (order_id)
    where o.is_delivered
    group by 1, 2
),

published as (
    select
        seller_id,
        order_month,
        reviewed_delivered_orders
    from {{ ref('fct_partner_satisfaction') }}
),

discrepancies as (
    select
        coalesce(p.seller_id, e.seller_id)       as seller_id,
        coalesce(p.order_month, e.order_month)    as order_month,
        e.expected_reviewed_delivered,
        p.reviewed_delivered_orders
    from published p
    full outer join expected e
        on p.seller_id = e.seller_id
       and p.order_month = e.order_month
    where coalesce(p.reviewed_delivered_orders, 0)
        != coalesce(e.expected_reviewed_delivered, 0)
)

select * from discrepancies
