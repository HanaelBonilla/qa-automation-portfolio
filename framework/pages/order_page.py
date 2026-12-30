from playwright.sync_api import Page


class OrderPage:
    def __init__(self, page: Page) -> None:
        self.page = page
        self.customer = page.get_by_test_id("customer")
        self.status = page.get_by_test_id("status")
        self.subtotal = page.get_by_test_id("subtotal")
        self.discount = page.get_by_test_id("discount")
        self.tax = page.get_by_test_id("tax")
        self.total = page.get_by_test_id("total")
        self.refunded = page.get_by_test_id("refunded")
        self.lines = page.get_by_role("table", name="Order lines").locator("tbody tr")
        self.card = page.get_by_label("Test card")
        self.pay_button = page.get_by_role("button", name="Pay")
        self.refund_amount = page.get_by_label("Refund amount")
        self.refund_button = page.get_by_role("button", name="Refund")
        self.error = page.get_by_role("alert")

    def open(self, order_id: int) -> "OrderPage":
        self.page.goto(f"/orders/{order_id}")
        return self

    def pay_with(self, card: str) -> None:
        self.card.select_option(label=card)
        self.pay_button.click()

    def refund(self, amount: str) -> None:
        self.refund_amount.fill(amount)
        self.refund_button.click()
