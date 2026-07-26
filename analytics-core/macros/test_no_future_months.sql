{#
    Custom generic test: assert a month/date column is never in the future.

    A metric row dated after today almost always means a timezone or
    date-truncation bug upstream. Written as a reusable generic test so any
    time-grained model can adopt the same guard with one line in its schema:

        tests:
          - no_future_months:
              column_name: order_month
#}

{% test no_future_months(model, column_name) %}

with validation as (
    select {{ column_name }} as month_value
    from {{ model }}
    where {{ column_name }} > current_date()
)

select * from validation

{% endtest %}
