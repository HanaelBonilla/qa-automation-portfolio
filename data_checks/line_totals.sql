-- A line total must equal quantity times the unit price charged.
SELECT id, order_id, quantity, unit_price_cents, line_total_cents
FROM order_items
WHERE line_total_cents <> quantity * unit_price_cents;
