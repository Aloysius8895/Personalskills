select o.order_id, c.customer_key, o.order_date, o.amount,
       case when o.status = 'refunded' then -o.amount else o.amount end as net_amount
from {{ ref('stg_orders') }} o
join {{ ref('dim_customer') }} c using (customer_id)
