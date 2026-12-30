from playwright.sync_api import Page


class ReportPage:
    def __init__(self, page: Page) -> None:
        self.page = page
        self.refresh_button = page.get_by_role("button", name="Refresh report")
        self.rows = page.get_by_role("table", name="Daily sales").locator("tbody tr")
        self.error = page.get_by_role("alert")

    def open(self) -> "ReportPage":
        self.page.goto("/reports")
        return self
