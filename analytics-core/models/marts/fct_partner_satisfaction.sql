-- Mart: the partner-satisfaction fact the business consumes.
-- Thin by design -- all logic lives in the intermediate model so the
-- definition has exactly one home. This table is where the contract tests
-- in _marts.yml are enforced on every run.
with satisfaction as (
    select * from {{ ref('int_partner_satisfaction') }}
),

sellers as (
    select seller_id, seller_state from {{ ref('stg_sellers') }}
)

select
    s.seller_id,
    sel.seller_state,
    s.order_month,
    s.reviewed_delivered_orders,
    round(s.avg_review_score, 3) as avg_review_score,
    s.promoter_reviews,
    round(s.promoter_rate, 4)   as promoter_rate
from satisfaction s
left join sellers sel using (seller_id)
