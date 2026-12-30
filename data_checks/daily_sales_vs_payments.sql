-- Every day in the report must match the approved payments of that day, in both
-- directions: days that are missing from the report fail as well as extra ones.
WITH source AS (
    SELECT
        DATE(created_at) AS sales_date,
        COUNT(CASE WHEN kind = 'charge' THEN 1 END) AS paid_orders,
        COALESCE(SUM(CASE WHEN kind = 'charge' THEN amount_cents END), 0) AS gross_cents,
        COALESCE(SUM(CASE WHEN kind = 'refund' THEN amount_cents END), 0) AS refunds_cents,
        SUM(CASE kind WHEN 'charge' THEN amount_cents ELSE -amount_cents END) AS net_cents
    FROM payments
    WHERE status = 'approved'
    GROUP BY DATE(created_at)
),
report AS (
    SELECT sales_date, paid_orders, gross_cents, refunds_cents, net_cents
    FROM daily_sales
)
SELECT 'missing or wrong in report' AS problem, * FROM (SELECT * FROM source EXCEPT SELECT * FROM report)
UNION ALL
SELECT 'unexpected in report' AS problem, * FROM (SELECT * FROM report EXCEPT SELECT * FROM source);
