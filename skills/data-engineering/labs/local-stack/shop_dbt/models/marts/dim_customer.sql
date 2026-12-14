-- Rebuilt on every run, so the key can change between runs. Fine for a toy;
-- a real dimension keeps stable surrogate keys and history (see scripts/scd2.py, dbt snapshots).
select row_number() over (order by customer_id) as customer_key, customer_id, customer_name, country
from {{ ref('stg_customers') }}
