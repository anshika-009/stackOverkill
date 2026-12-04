"""Sales tax. Rates are in basis points (1% = 100)."""

from harbor.checkout.money import round_half_up

RATES = {"standard": 825, "reduced": 250, "exempt": 0}


def tax_for(lines) -> int:
    """lines is an iterable of (tax_class, taxable_cents).

    Each tax class is taxed on the total of its lines, rounded once per class.
    """
    totals = {}
    for tax_class, cents in lines:
        totals[tax_class] = totals.get(tax_class, 0) + cents
    return sum(round_half_up(cents * RATES[tax_class], 10000) for tax_class, cents in totals.items())