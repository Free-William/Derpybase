-- Both marts must cover the same payments in the same currency.
with by_customer as (
    select customer_id, round(sum(amount), 2) as order_value
    from {{ ref('orders') }}
    group by customer_id
)
select customer_id, order_value, customer_lifetime_value
from {{ ref('customers') }}
full outer join by_customer using (customer_id)
where round(customer_lifetime_value, 2) is distinct from order_value
