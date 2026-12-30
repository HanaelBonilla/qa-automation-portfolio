from concurrent.futures import ThreadPoolExecutor

import pytest


def test_created_order_can_be_read_back(api):
    created = api.create_order({"MOUSE": 2, "MUG": 1}, customer="Ana Mora").json()

    stored = api.get_order(created["id"])

    assert stored.status_code == 200
    assert stored.json() == created
    assert created["customer_name"] == "Ana Mora"
    assert created["status"] == "pending"
    assert [
        (line["sku"], line["quantity"], line["line_total_cents"]) for line in created["items"]
    ] == [("MOUSE", 2, 4998), ("MUG", 1, 1235)]


LINE = {"sku": "MUG", "quantity": 1}


@pytest.mark.parametrize(
    "payload",
    [
        pytest.param({"customer_name": "Ana", "items": []}, id="no-items"),
        pytest.param({"customer_name": "   ", "items": [LINE]}, id="blank-customer"),
        pytest.param({"customer_name": "Ana", "items": [LINE, LINE]}, id="repeated-product"),
        pytest.param(
            {"customer_name": "Ana", "items": [{"sku": "MUG", "quantity": 0}]}, id="zero-quantity"
        ),
        pytest.param(
            {"customer_name": "Ana", "items": [{"sku": "MUG", "quantity": -1}]},
            id="negative-quantity",
        ),
        pytest.param(
            {"customer_name": "Ana", "items": [{**LINE, "unit_price_cents": 1}]},
            id="client-sends-its-own-price",
        ),
    ],
)
def test_invalid_order_is_rejected(api, payload):
    assert api.create_order_raw(payload).status_code == 422
    assert api.stock_of("MUG") == 100


def test_unknown_product_and_order_return_404(api):
    assert api.create_order({"UNKNOWN": 1}).json()["code"] == "product_not_found"
    assert api.get_order(999).json()["code"] == "order_not_found"


def test_failed_order_does_not_reserve_any_stock(api):
    response = api.create_order({"MUG": 3, "POSTER": 2})

    assert response.status_code == 409
    assert response.json()["code"] == "insufficient_stock"
    assert api.stock_of("MUG") == 100
    assert api.stock_of("POSTER") == 1


def test_last_unit_is_sold_only_once_under_concurrency(api):
    with ThreadPoolExecutor(max_workers=8) as pool:
        responses = list(pool.map(lambda _: api.create_order({"POSTER": 1}), range(8)))

    assert sorted(response.status_code for response in responses) == [201] + [409] * 7
    assert api.stock_of("POSTER") == 0


def test_cancelling_returns_stock_once(api):
    order = api.placed_order({"MUG": 5, "MOUSE": 2})
    assert api.stock_of("MUG") == 95

    assert api.cancel(order["id"]).json()["status"] == "cancelled"
    assert api.cancel(order["id"]).status_code == 409

    assert api.stock_of("MUG") == 100
    assert api.stock_of("MOUSE") == 100


def test_paid_order_cannot_be_cancelled(api):
    order = api.paid_order({"MUG": 1})

    assert api.cancel(order["id"]).json()["code"] == "order_not_pending"
