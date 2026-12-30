-- An order subtotal must equal the sum of its lines; an order without lines also fails.
SELECT o.id, o.subtotal_cents, SUM(i.line_total_cents) AS lines_cents
FROM orders AS o
LEFT JOIN order_items AS i ON i.order_id = o.id
GROUP BY o.id
HAVING o.subtotal_cents <> COALESCE(SUM(i.line_total_cents), 0) OR COUNT(i.id) = 0;
