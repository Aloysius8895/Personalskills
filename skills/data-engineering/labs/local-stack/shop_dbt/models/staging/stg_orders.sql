select id as order_id, customer_id, cast(amount as decimal(10,2)) as amount,
       status, cast(updated_at as date) as order_date
from {{ source('raw','orders') }}
