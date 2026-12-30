"""Expected amounts are worked out by hand, never with the application's own code."""

import pytest


@pytest.mark.parametrize(
    ("items", "subtotal", "discount", "tax", "total"),
    [
        pytest.param({"NOTEBOOK": 1}, 5000, 0, 650, 5650, id="no-discount"),
        pytest.param({"MOUSE": 4}, 9996, 0, 1299, 11295, id="just-below-threshold"),
        pytest.param({"NOTEBOOK": 2}, 10000, 1000, 1170, 10170, id="exactly-at-threshold"),
        pytest.param({"STICKER": 1}, 250, 0, 33, 283, id="half-cent-of-tax-rounds-up"),
        pytest.param(
            {"MONITOR": 1, "MUG": 1}, 20225, 2023, 2366, 20568, id="half-cent-of-discount-rounds-up"
        ),
    ],
)
def test_order_totals(api, items, subtotal, discount, tax, total):
    response = api.create_order(items)

    assert response.status_code == 201
    order = response.json()
    assert (
        order["subtotal_cents"],
        order["discount_cents"],
        order["tax_cents"],
        order["total_cents"],
    ) == (subtotal, discount, tax, total)
