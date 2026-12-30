from playwright.sync_api import expect

from framework.data_checks import execute
from framework.pages import ReportPage


def test_report_shows_sales_net_of_refunds(api, page, database):
    order = api.paid_order({"NOTEBOOK": 2})
    api.paid_order({"STICKER": 1})
    api.refund(order["id"], 1000).raise_for_status()
    # A fixed date keeps the test independent of the clock, including at midnight.
    execute(database, "UPDATE payments SET created_at = '2024-03-15 12:00:00'")

    report = ReportPage(page).open()
    report.refresh_button.click()

    # Charges: 101.70 + 2.83 = 104.53. Net of the 10.00 refund: 94.53.
    expect(report.rows).to_have_count(1)
    expect(report.rows.locator("td")).to_have_text(
        ["2024-03-15", "2", "$104.53", "$10.00", "$94.53"]
    )
