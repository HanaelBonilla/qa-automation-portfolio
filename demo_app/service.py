"""Business operations for orders, payments and the daily sales report."""

import sqlite3
from typing import Dict, List, Optional

from demo_app.db import transaction
from demo_app.pricing import calculate_totals

DECLINED_CARD = "tok_declined"


class DomainError(Exception):
    """A business rule was violated; carries the HTTP status and a stable code."""

    def __init__(self, status: int, code: str, message: str) -> None:
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message


def list_products() -> List[Dict]:
    with transaction() as db:
        rows = db.execute("SELECT sku, name, unit_price_cents, stock FROM products ORDER BY id")
        return [dict(row) for row in rows]


def _load_order(db: sqlite3.Connection, order_id: int) -> Dict:
    row = db.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
    if row is None:
        raise DomainError(404, "order_not_found", f"Order {order_id} does not exist")
    items = db.execute(
        "SELECT p.sku, p.name, i.quantity, i.unit_price_cents, i.line_total_cents"
        " FROM order_items i JOIN products p ON p.id = i.product_id"
        " WHERE i.order_id = ? ORDER BY i.id",
        (order_id,),
    )
    money = db.execute(
        "SELECT COALESCE(SUM(CASE WHEN kind = 'charge' THEN amount_cents END), 0) AS paid_cents,"
        " COALESCE(SUM(CASE WHEN kind = 'refund' THEN amount_cents END), 0) AS refunded_cents"
        " FROM payments WHERE order_id = ? AND status = 'approved'",
        (order_id,),
    ).fetchone()
    return {**dict(row), "items": [dict(item) for item in items], **dict(money)}


def get_order(order_id: int) -> Dict:
    with transaction() as db:
        return _load_order(db, order_id)


def create_order(customer_name: str, quantities: Dict[str, int]) -> Dict:
    with transaction() as db:
        lines = []
        for sku, quantity in quantities.items():
            product = db.execute("SELECT * FROM products WHERE sku = ?", (sku,)).fetchone()
            if product is None:
                raise DomainError(404, "product_not_found", f"Product {sku} does not exist")
            if product["stock"] < quantity:
                raise DomainError(
                    409, "insufficient_stock", f"Only {product['stock']} left of {product['name']}"
                )
            price = product["unit_price_cents"]
            lines.append((product["id"], quantity, price, price * quantity))

        totals = calculate_totals(sum(line[3] for line in lines))
        order_id = db.execute(
            "INSERT INTO orders (customer_name, status, subtotal_cents, discount_cents,"
            " tax_cents, total_cents) VALUES (?, 'pending', ?, ?, ?, ?)",
            (
                customer_name,
                totals.subtotal_cents,
                totals.discount_cents,
                totals.tax_cents,
                totals.total_cents,
            ),
        ).lastrowid
        for product_id, quantity, price, line_total in lines:
            db.execute(
                "INSERT INTO order_items (order_id, product_id, quantity, unit_price_cents,"
                " line_total_cents) VALUES (?, ?, ?, ?, ?)",
                (order_id, product_id, quantity, price, line_total),
            )
            db.execute("UPDATE products SET stock = stock - ? WHERE id = ?", (quantity, product_id))
        return _load_order(db, order_id)


def cancel_order(order_id: int) -> Dict:
    with transaction() as db:
        order = _load_order(db, order_id)
        if order["status"] != "pending":
            raise DomainError(409, "order_not_pending", "Only pending orders can be cancelled")
        db.execute(
            "UPDATE products SET stock = stock + (SELECT quantity FROM order_items"
            " WHERE order_id = ? AND product_id = products.id)"
            " WHERE id IN (SELECT product_id FROM order_items WHERE order_id = ?)",
            (order_id, order_id),
        )
        db.execute("UPDATE orders SET status = 'cancelled' WHERE id = ?", (order_id,))
        return _load_order(db, order_id)


def pay_order(order_id: int, card_token: str, idempotency_key: Optional[str]) -> Dict:
    with transaction() as db:
        order = _load_order(db, order_id)
        previous = None
        if idempotency_key:
            previous = db.execute(
                "SELECT * FROM payments WHERE idempotency_key = ?", (idempotency_key,)
            ).fetchone()
        if previous is not None:
            if previous["order_id"] != order_id:
                raise DomainError(409, "idempotency_conflict", "Key already used by another order")
            status = previous["status"]
        else:
            if order["status"] != "pending":
                raise DomainError(409, "order_not_pending", "Only pending orders can be paid")
            status = "declined" if card_token == DECLINED_CARD else "approved"
            db.execute(
                "INSERT INTO payments (order_id, kind, status, amount_cents, idempotency_key)"
                " VALUES (?, 'charge', ?, ?, ?)",
                (order_id, status, order["total_cents"], idempotency_key),
            )
            if status == "approved":
                db.execute("UPDATE orders SET status = 'paid' WHERE id = ?", (order_id,))
        result = _load_order(db, order_id)
    # Raised after the commit so that the declined attempt stays on record.
    if status == "declined":
        raise DomainError(402, "card_declined", "The card was declined")
    return result


def refund_order(order_id: int, amount_cents: int) -> Dict:
    with transaction() as db:
        order = _load_order(db, order_id)
        if order["status"] not in ("paid", "partially_refunded"):
            raise DomainError(409, "order_not_refundable", "Only paid orders can be refunded")
        remaining = order["paid_cents"] - order["refunded_cents"]
        if amount_cents > remaining:
            raise DomainError(409, "refund_exceeds_payment", "Refund exceeds the amount paid")
        db.execute(
            "INSERT INTO payments (order_id, kind, status, amount_cents)"
            " VALUES (?, 'refund', 'approved', ?)",
            (order_id, amount_cents),
        )
        status = "refunded" if amount_cents == remaining else "partially_refunded"
        db.execute("UPDATE orders SET status = ? WHERE id = ?", (status, order_id))
        return _load_order(db, order_id)


def refresh_daily_sales() -> List[Dict]:
    """Rebuild the report from payments, so running it twice cannot double count."""
    with transaction() as db:
        db.execute("DELETE FROM daily_sales")
        db.execute(
            """
            INSERT INTO daily_sales (sales_date, paid_orders, gross_cents, refunds_cents, net_cents)
            SELECT sales_date, paid_orders, gross, refunds, gross - refunds
            FROM (
                SELECT DATE(created_at) AS sales_date,
                       SUM(kind = 'charge') AS paid_orders,
                       SUM(CASE WHEN kind = 'charge' THEN amount_cents ELSE 0 END) AS gross,
                       SUM(CASE WHEN kind = 'refund' THEN amount_cents ELSE 0 END) AS refunds
                FROM payments
                WHERE status = 'approved'
                GROUP BY DATE(created_at)
            )
            """
        )
        return _read_daily_sales(db)


def _read_daily_sales(db: sqlite3.Connection) -> List[Dict]:
    return [dict(row) for row in db.execute("SELECT * FROM daily_sales ORDER BY sales_date")]


def get_daily_sales() -> List[Dict]:
    with transaction() as db:
        return _read_daily_sales(db)
