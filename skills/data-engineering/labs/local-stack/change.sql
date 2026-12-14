-- Day 2 changes: one order refunded (an UPDATE), one new order (an INSERT).
update orders set status = 'refunded', updated_at = now() where id = 11;
insert into orders (id, customer_id, amount, status) values (13, 2, 15.00, 'paid')
  on conflict (id) do nothing;
