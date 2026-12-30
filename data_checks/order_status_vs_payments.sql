-- The status of an order must agree with the money actually charged and refunded.
WITH money AS (
    SELECT
        o.id,
        o.status,
        o.total_cents,
        COALESCE(SUM(CASE WHEN p.kind = 'charge' THEN p.amount_cents END), 0) AS charged,
        COALESCE(SUM(CASE WHEN p.kind = 'refund' THEN p.amount_cents END), 0) AS refunded
    FROM orders AS o
    LEFT JOIN payments AS p ON p.order_id = o.id AND p.status = 'approved'
    GROUP BY o.id
)
SELECT id, status, total_cents, charged, refunded
FROM money
WHERE NOT CASE status
    WHEN 'pending' THEN charged = 0 AND refunded = 0
    WHEN 'cancelled' THEN charged = 0 AND refunded = 0
    WHEN 'paid' THEN charged = total_cents AND refunded = 0
    WHEN 'partially_refunded' THEN charged = total_cents AND refunded > 0 AND refunded < charged
    WHEN 'refunded' THEN charged = total_cents AND refunded = charged
    ELSE 0
END;
