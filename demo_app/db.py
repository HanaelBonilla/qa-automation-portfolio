"""SQLite schema, seed data and transaction handling."""

import os
import sqlite3
from contextlib import contextmanager
from typing import Iterator

SCHEMA = """
CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY,
    sku TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    unit_price_cents INTEGER NOT NULL,
    initial_stock INTEGER NOT NULL,
    stock INTEGER NOT NULL CHECK (stock >= 0)
);
CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_name TEXT NOT NULL,
    status TEXT NOT NULL,
    subtotal_cents INTEGER NOT NULL,
    discount_cents INTEGER NOT NULL,
    tax_cents INTEGER NOT NULL,
    total_cents INTEGER NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS order_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id INTEGER NOT NULL REFERENCES orders (id),
    product_id INTEGER NOT NULL REFERENCES products (id),
    quantity INTEGER NOT NULL,
    unit_price_cents INTEGER NOT NULL,
    line_total_cents INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS payments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id INTEGER NOT NULL REFERENCES orders (id),
    kind TEXT NOT NULL CHECK (kind IN ('charge', 'refund')),
    status TEXT NOT NULL CHECK (status IN ('approved', 'declined')),
    amount_cents INTEGER NOT NULL,
    idempotency_key TEXT UNIQUE,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS daily_sales (
    sales_date TEXT PRIMARY KEY,
    paid_orders INTEGER NOT NULL,
    gross_cents INTEGER NOT NULL,
    refunds_cents INTEGER NOT NULL,
    net_cents INTEGER NOT NULL
);
"""

# Prices are chosen to reach the edges of the pricing rules: two notebooks hit the
# discount threshold exactly, and one sticker produces half a cent of tax.
PRODUCTS = [
    (1, "NOTEBOOK", "Hardcover notebook", 5_000, 100),
    (2, "MOUSE", "Wireless mouse", 2_499, 100),
    (3, "MONITOR", "24-inch monitor", 18_990, 100),
    (4, "MUG", "Ceramic mug", 1_235, 100),
    (5, "STICKER", "Laptop sticker", 250, 100),
    (6, "POSTER", "Limited poster", 1_500, 1),
]


def database_path() -> str:
    return os.environ.get("DEMO_DB_PATH", "demo.db")


@contextmanager
def transaction(path: str = "") -> Iterator[sqlite3.Connection]:
    """Open a connection holding the write lock; commit on success, else roll back."""
    connection = sqlite3.connect(path or database_path(), timeout=10, isolation_level=None)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    try:
        connection.execute("BEGIN IMMEDIATE")
        yield connection
        connection.execute("COMMIT")
    except BaseException:
        if connection.in_transaction:
            connection.execute("ROLLBACK")
        raise
    finally:
        connection.close()


def _seed(connection: sqlite3.Connection) -> None:
    connection.executemany(
        "INSERT INTO products (id, sku, name, unit_price_cents, initial_stock, stock)"
        " VALUES (?, ?, ?, ?, ?, ?)",
        [(*product, product[-1]) for product in PRODUCTS],
    )


def initialize(path: str = "") -> None:
    """Create the schema and seed products if the database is empty."""
    connection = sqlite3.connect(path or database_path())
    connection.executescript(SCHEMA)
    connection.close()
    with transaction(path) as connection:
        if connection.execute("SELECT COUNT(*) FROM products").fetchone()[0] == 0:
            _seed(connection)


def reset(path: str) -> None:
    """Return the database to its seeded state."""
    with transaction(path) as connection:
        for table in ("daily_sales", "payments", "order_items", "orders", "products"):
            connection.execute(f"DELETE FROM {table}")
        connection.execute("DELETE FROM sqlite_sequence")
        _seed(connection)
