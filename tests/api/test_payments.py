import pytest

from framework.api_client import DECLINED_CARD


def test_approved_payment_charges_the_order_total(api):
    order = api.placed_order({"NOTEBOOK": 2})

    paid = api.pay(order["id"]).json()

    assert paid["status"] == "paid"
    assert paid["paid_cents"] == 10170


def test_declined_payment_leaves_the_order_payable(api):
    order = api.placed_order({"MUG": 1})

    declined = api.pay(order["id"], card=DECLINED_CARD)

    assert declined.status_code == 402
    assert declined.json()["code"] == "card_declined"
    assert api.get_order(order["id"]).json()["paid_cents"] == 0
    assert api.pay(order["id"]).json()["status"] == "paid"


def test_retry_with_same_idempotency_key_does_not_charge_twice(api):
    order = api.placed_order({"MUG": 1})

    first = api.pay(order["id"], idempotency_key="retry-1")
    second = api.pay(order["id"], idempotency_key="retry-1")

    assert first.status_code == second.status_code == 200
    assert second.json() == first.json()


def test_idempotency_key_cannot_be_reused_for_another_order(api):
    first = api.placed_order({"MUG": 1})
    second = api.placed_order({"MUG": 1})
    api.pay(first["id"], idempotency_key="shared")

    response = api.pay(second["id"], idempotency_key="shared")

    assert response.json()["code"] == "idempotency_conflict"
    assert api.get_order(second["id"]).json()["status"] == "pending"


def test_paying_twice_is_rejected(api):
    order = api.paid_order({"MUG": 1})

    assert api.pay(order["id"]).json()["code"] == "order_not_pending"


def test_partial_refunds_add_up_to_a_full_refund(api):
    order = api.paid_order({"NOTEBOOK": 1})

    partial = api.refund(order["id"], 2000).json()
    full = api.refund(order["id"], 3650).json()

    assert (partial["status"], partial["refunded_cents"]) == ("partially_refunded", 2000)
    assert (full["status"], full["refunded_cents"]) == ("refunded", 5650)


def test_refunds_cannot_exceed_what_is_left(api):
    order = api.paid_order({"NOTEBOOK": 1})
    api.refund(order["id"], 2000).raise_for_status()

    response = api.refund(order["id"], 3651)

    assert response.json()["code"] == "refund_exceeds_payment"
    assert api.get_order(order["id"]).json()["refunded_cents"] == 2000


@pytest.mark.parametrize("amount", [0, -100, 10.5])
def test_invalid_refund_amount_is_rejected(api, amount):
    order = api.paid_order({"NOTEBOOK": 1})

    assert api.refund(order["id"], amount).status_code == 422


def test_unpaid_order_cannot_be_refunded(api):
    order = api.placed_order({"NOTEBOOK": 1})

    assert api.refund(order["id"], 100).json()["code"] == "order_not_refundable"
