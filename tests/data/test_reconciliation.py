import pytest

from framework.data_checks import CHECK_NAMES, execute, query, violations


@pytest.mark.parametrize("check", CHECK_NAMES)
def test_data_check_finds_no_violations(sales_data, check):
    assert violations(sales_data, check) == []


def test_report_refresh_is_idempotent(sales_data, api):
    before = api.daily_sales().json()

    assert len(before) == 3
    assert api.refresh_daily_sales().json() == before


def test_report_net_matches_a_hand_calculated_total(sales_data):
    # Charges 2.83 + 205.68 + 101.70 + 132.21, minus refunds 12.34 + 132.21.
    assert query(sales_data, "SELECT SUM(net_cents) AS net FROM daily_sales") == [{"net": 29787}]


# A check that never fails is worthless, so each one must catch a planted error.
CORRUPTIONS = {
    "line_totals": "UPDATE order_items SET line_total_cents = line_total_cents + 1 WHERE id = 1",
    "order_subtotals": "DELETE FROM order_items WHERE id = 1",
    "order_pricing": "UPDATE orders SET tax_cents = tax_cents - 1, total_cents = total_cents - 1"
    " WHERE id = 4",
    "order_status_vs_payments": "UPDATE orders SET status = 'paid' WHERE id = 1",
    "stock_movements": "UPDATE products SET stock = stock + 1 WHERE sku = 'MUG'",
    "daily_sales_vs_payments": "UPDATE daily_sales SET net_cents = gross_cents"
    " WHERE refunds_cents > 0",
}


def test_every_check_has_a_planted_error():
    assert sorted(CORRUPTIONS) == CHECK_NAMES


@pytest.mark.parametrize("check", CHECK_NAMES)
def test_data_check_detects_a_planted_error(sales_data, check):
    assert execute(sales_data, CORRUPTIONS[check]) > 0

    assert violations(sales_data, check)
