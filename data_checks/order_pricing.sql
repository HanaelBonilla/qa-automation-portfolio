-- Recalculate discount (10% from 100.00), tax (13% after discount) and total from the
-- subtotal. Adding 50 before the integer division rounds half a cent up.
WITH discounted AS (
    SELECT
        *,
        CASE WHEN subtotal_cents >= 10000 THEN (subtotal_cents * 10 + 50) / 100 ELSE 0 END
            AS expected_discount
    FROM orders
),
expected AS (
    SELECT
        *,
        ((subtotal_cents - expected_discount) * 13 + 50) / 100 AS expected_tax
    FROM discounted
)
SELECT id, subtotal_cents, discount_cents, expected_discount, tax_cents, expected_tax, total_cents
FROM expected
WHERE discount_cents <> expected_discount
    OR tax_cents <> expected_tax
    OR total_cents <> subtotal_cents - expected_discount + expected_tax;
