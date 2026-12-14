-- Toy OLTP source: a small shop. Run once against the practice Postgres.
create table if not exists customers (
  id int primary key, name text, country text,
  updated_at timestamptz not null default now());
create table if not exists orders (
  id int primary key, customer_id int references customers(id),
  amount numeric(10,2), status text,
  updated_at timestamptz not null default now());
insert into customers (id, name, country) values (1, 'Ali', 'MY'), (2, 'Bea', 'SG')
  on conflict (id) do nothing;
insert into orders (id, customer_id, amount, status) values
  (10, 1, 25.50, 'paid'), (11, 2, 40.00, 'paid'), (12, 1, 9.90, 'refunded')
  on conflict (id) do nothing;
