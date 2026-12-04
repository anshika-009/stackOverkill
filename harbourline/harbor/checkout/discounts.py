"""Bulk pricing and coupons."""

from dataclasses import dataclass

from harbor.checkout.money import round_half_up

BULK_QUANTITY = 10
BULK_PERCENT = 5


@dataclass(frozen=True)
class Coupon:
    code: str
    kind: str  # "percent" or "fixed"
    value: int  # whole percent, or cents
    min_spend_cents: int = 0


COUPONS = {
    "HARBOUR10": Coupon("HARBOUR10", "percent", 10),
    "TAKE5": Coupon("TAKE5", "fixed", 500, min_spend_cents=2000),
    "CREW15": Coupon("CREW15", "percent", 15, min_spend_cents=10000),
}


class CouponError(ValueError):
    pass


def bulk_discount(unit_price_cents: int, quantity: int) -> int:
    if quantity >= BULK_QUANTITY:
        return round_half_up(unit_price_cents * quantity * BULK_PERCENT, 100)
    return 0


def coupon_discount(code: str, eligible_cents: int) -> int:
    coupon = COUPONS.get(code)
    if coupon is None:
        raise CouponError(f"unknown coupon: {code}")
    if eligible_cents < coupon.min_spend_cents:
        raise CouponError(f"{code} needs a larger order")
    if coupon.kind == "percent":
        return round_half_up(eligible_cents * coupon.value, 100)
    return min(coupon.value, eligible_cents)


def allocate(total_cents: int, weights: list) -> list:
    """Split total_cents across lines in proportion to their weights."""
    weight_sum = sum(weights)
    if weight_sum == 0:
        return [0 for _ in weights]
    shares = [total_cents * w // weight_sum for w in weights]
    # Hand the spare cents, one each, to the lines that lost the largest fraction.
    # On a tie the earlier line wins.
    remainders = [total_cents * w % weight_sum for w in weights]
    order = sorted(range(len(weights)), key=lambda i: (-remainders[i], i))
    for i in order[: total_cents - sum(shares)]:
        shares[i] += 1
    return shares