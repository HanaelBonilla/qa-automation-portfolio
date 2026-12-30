import pytest
from playwright.sync_api import expect

from framework.data_checks import query
from framework.pages import CatalogPage, OrderPage


@pytest.fixture
def catalog(page) -> CatalogPage:
    return CatalogPage(page).open()


@pytest.fixture
def order_page(page) -> OrderPage:
    return OrderPage(page)


def test_customer_creates_and_pays_an_order(catalog, order_page, database):
    catalog.order("Ana Mora", {"24-inch monitor": 1, "Ceramic mug": 1})

    expect(order_page.customer).to_have_text("Ana Mora")
    expect(order_page.status).to_have_text("pending")
    expect(order_page.lines).to_have_count(2)
    expect(order_page.lines.nth(0)).to_contain_text("$189.90")
    expect(order_page.subtotal).to_have_text("$202.25")
    expect(order_page.discount).to_have_text("$20.23")
    expect(order_page.tax).to_have_text("$23.66")
    expect(order_page.total).to_have_text("$205.68")

    order_page.pay_with("Approved card")

    expect(order_page.status).to_have_text("paid")
    expect(order_page.pay_button).to_be_hidden()
    # What the customer saw is what was actually charged.
    assert query(database, "SELECT kind, status, amount_cents FROM payments") == [
        {"kind": "charge", "status": "approved", "amount_cents": 20568}
    ]


def test_customer_can_retry_after_a_declined_card(api, order_page):
    order_page.open(api.placed_order({"MUG": 1})["id"])

    order_page.pay_with("Declined card")
    expect(order_page.error).to_have_text("The card was declined")
    expect(order_page.status).to_have_text("pending")

    order_page.pay_with("Approved card")
    expect(order_page.status).to_have_text("paid")
    expect(order_page.error).to_be_empty()


def test_partial_refund_is_shown(api, order_page):
    order_page.open(api.paid_order({"NOTEBOOK": 1})["id"])

    order_page.refund("19.99")

    expect(order_page.refunded).to_have_text("$19.99")
    expect(order_page.status).to_have_text("partially refunded")


def test_out_of_stock_error_keeps_the_form_filled(catalog):
    catalog.order("Ana Mora", {"Limited poster": 2})

    expect(catalog.error).to_have_text("Only 1 left of Limited poster")
    expect(catalog.customer).to_have_value("Ana Mora")
    expect(catalog.quantity_of("Limited poster")).to_have_value("2")


def test_empty_order_is_not_submitted(catalog):
    catalog.order("Ana Mora", {})

    expect(catalog.error).to_have_text("Add at least one product.")


def test_server_failure_shows_a_readable_message(page, catalog):
    page.route("**/api/orders", lambda route: route.fulfill(status=500, body="boom"))

    catalog.order("Ana Mora", {"Ceramic mug": 1})

    expect(catalog.error).to_have_text("Something went wrong. Please try again.")
    expect(catalog.submit).to_be_enabled()
