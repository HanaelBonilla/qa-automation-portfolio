"""Thin client for the orders API.

Methods return the raw response, so tests can assert on failures as well as
successes. `placed_order` and `paid_order` are for test setup and fail loudly.
"""

from typing import Dict, Optional

import httpx

APPROVED_CARD = "tok_approved"
DECLINED_CARD = "tok_declined"


class OrdersApi:
    def __init__(self, http: httpx.Client) -> None:
        self._http = http

    def products(self) -> httpx.Response:
        return self._http.get("/api/products")

    def create_order(self, items: Dict[str, int], customer: str = "Test Customer"):
        lines = [{"sku": sku, "quantity": quantity} for sku, quantity in items.items()]
        return self.create_order_raw({"customer_name": customer, "items": lines})

    def create_order_raw(self, payload: Dict) -> httpx.Response:
        return self._http.post("/api/orders", json=payload)

    def get_order(self, order_id: int) -> httpx.Response:
        return self._http.get(f"/api/orders/{order_id}")

    def cancel(self, order_id: int) -> httpx.Response:
        return self._http.post(f"/api/orders/{order_id}/cancel")

    def pay(
        self, order_id: int, card: str = APPROVED_CARD, idempotency_key: Optional[str] = None
    ) -> httpx.Response:
        headers = {"Idempotency-Key": idempotency_key} if idempotency_key else {}
        return self._http.post(
            f"/api/orders/{order_id}/payments", json={"card_token": card}, headers=headers
        )

    def refund(self, order_id: int, amount_cents: int) -> httpx.Response:
        return self._http.post(
            f"/api/orders/{order_id}/refunds", json={"amount_cents": amount_cents}
        )

    def daily_sales(self) -> httpx.Response:
        return self._http.get("/api/reports/daily-sales")

    def refresh_daily_sales(self) -> httpx.Response:
        return self._http.post("/api/reports/daily-sales/refresh")

    def stock_of(self, sku: str) -> int:
        products = self.products().raise_for_status().json()
        return next(product["stock"] for product in products if product["sku"] == sku)

    def placed_order(self, items: Dict[str, int]) -> Dict:
        return self.create_order(items).raise_for_status().json()

    def paid_order(self, items: Dict[str, int]) -> Dict:
        order = self.placed_order(items)
        return self.pay(order["id"]).raise_for_status().json()
