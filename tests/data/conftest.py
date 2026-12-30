import pytest

from framework.api_client import DECLINED_CARD
from framework.data_checks import execute


@pytest.fixture
def sales_data(api, database):
    """Orders in every state, created through the API and spread over three days."""
    api.placed_order({"MUG": 2})
    api.cancel(api.placed_order({"MOUSE": 3})["id"]).raise_for_status()
    declined = api.placed_order({"STICKER": 3})
    assert api.pay(declined["id"], card=DECLINED_CARD).status_code == 402
    api.paid_order({"STICKER": 1})
    api.paid_order({"MONITOR": 1, "MUG": 1})
    partial = api.paid_order({"NOTEBOOK": 2})
    api.refund(partial["id"], 1234).raise_for_status()
    full = api.paid_order({"MOUSE": 4, "POSTER": 1})
    api.refund(full["id"], full["total_cents"]).raise_for_status()

    execute(
        database,
        "UPDATE payments SET created_at = DATE('2024-03-01', '+' || (id % 3) || ' days')",
    )
    api.refresh_daily_sales().raise_for_status()
    return database
