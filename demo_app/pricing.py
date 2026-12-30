"""Pricing rules. All money is integer cents, so no float ever touches a total."""

from dataclasses import dataclass

DISCOUNT_THRESHOLD_CENTS = 10_000
DISCOUNT_PERCENT = 10
TAX_PERCENT = 13


@dataclass(frozen=True)
class Totals:
    subtotal_cents: int
    discount_cents: int
    tax_cents: int
    total_cents: int


def percent_of(amount_cents: int, percent: int) -> int:
    """Return a percentage of an amount, rounding half a cent up."""
    return (amount_cents * percent + 50) // 100


def calculate_totals(subtotal_cents: int) -> Totals:
    """Apply the volume discount first, then tax on the discounted amount."""
    discount = 0
    if subtotal_cents >= DISCOUNT_THRESHOLD_CENTS:
        discount = percent_of(subtotal_cents, DISCOUNT_PERCENT)
    tax = percent_of(subtotal_cents - discount, TAX_PERCENT)
    return Totals(subtotal_cents, discount, tax, subtotal_cents - discount + tax)
