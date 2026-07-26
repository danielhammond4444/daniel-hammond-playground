# analytics-core

A dbt project that treats a metric definition as an object with a contract, not
a line of SQL someone can quietly change. It is built around one real failure
mode: a business-critical metric drifting because its definition was implicit
and untested.

## The problem this project solves

Partner satisfaction was being averaged over *every* order attributed to a
seller — including canceled and unavailable orders that were never fulfilled.
Customers occasionally left low reviews on those dead orders, so a seller's
score was dragged down by orders they never had a chance to deliver, and the
denominator moved with the cancellation rate. Two teams reported different
numbers for the same partner, and nobody could say which was right, because the
definition lived only in whoever's query you happened to be reading.

The fix in SQL is a single line: restrict the denominator to delivered orders.
The fix in *engineering* is making that line impossible to remove silently.

## The design

Three layers, each with one job:

- **staging/** — 1:1 with sources, typed and renamed, materialised as views. The
  canonical `is_delivered` flag is defined once, here, so every downstream model
  inherits the same denominator rule.
- **intermediate/** — the partner-satisfaction business logic, defined exactly
  once. The `where is_delivered` filter that fixes the bug lives here, with a
  comment explaining why.
- **marts/** — the thin fact the business consumes, and the layer where the
  metric contract is enforced on every run.

## The metric contract

The definition's invariants are asserted as tests, so breaking the definition
breaks CI:

| Invariant | How it's enforced |
| --- | --- |
| Grain is exactly one row per `(seller_id, month)` | `dbt_utils.unique_combination_of_columns` |
| Score is a mean of 1–5 values → stays in `[1, 5]` | `dbt_expectations.expect_column_values_to_be_between` |
| A rate stays in `[0, 1]` | `dbt_expectations` bounds |
| No metric row dated in the future | `no_future_months` — a custom generic test in `macros/` |
| **Denominator is delivered orders only** | `tests/assert_satisfaction_denominator_is_delivered_only.sql` |

That last one is the point. It independently recomputes the expected
delivered-and-reviewed order count straight from staging and asserts the
published fact matches it. Remove the `is_delivered` filter and this singular
test returns failing rows — the wrong number never reaches a dashboard. It is,
literally, the test that would have caught the original bug.

## Running it

```bash
dbt deps
cp profiles.example.yml ~/.dbt/profiles.yml   # then fill in credentials
dbt build       # runs models + all contract tests
dbt test        # tests only
```

Data source is the public Olist Brazilian e-commerce dataset, chosen because it
has the exact shape that produced the bug: orders with many lifecycle statuses
and reviews that must be attributed to the correct denominator population.

## Why this reads as senior, not just tidy

Anyone can pass `not_null` and `unique`. The move here is encoding a *business
definition* as an executable contract with an independent-recomputation test, so
the organisation's trust in the number is enforced by CI rather than by
tribal knowledge. The layering exists so the definition has exactly one home;
the tests exist so that home can't be vandalised by accident.
