-- Current stock must equal initial stock minus units in orders that were not cancelled.
SELECT p.sku, p.initial_stock, p.stock, COALESCE(SUM(sold.quantity), 0) AS units_sold
FROM products AS p
LEFT JOIN (
    SELECT i.product_id, i.quantity
    FROM order_items AS i
    JOIN orders AS o ON o.id = i.order_id
    WHERE o.status <> 'cancelled'
) AS sold ON sold.product_id = p.id
GROUP BY p.id
HAVING p.stock <> p.initial_stock - COALESCE(SUM(sold.quantity), 0);
