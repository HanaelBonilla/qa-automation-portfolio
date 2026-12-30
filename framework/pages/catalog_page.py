from typing import Dict

from playwright.sync_api import Page


class CatalogPage:
    def __init__(self, page: Page) -> None:
        self.page = page
        self.customer = page.get_by_label("Customer name")
        self.submit = page.get_by_role("button", name="Create order")
        self.error = page.get_by_role("alert")

    def open(self) -> "CatalogPage":
        self.page.goto("/")
        return self

    def quantity_of(self, product: str):
        return self.page.get_by_label(f"Quantity of {product}")

    def order(self, customer: str, quantities: Dict[str, int]) -> None:
        self.customer.fill(customer)
        for product, quantity in quantities.items():
            self.quantity_of(product).fill(str(quantity))
        self.submit.click()
