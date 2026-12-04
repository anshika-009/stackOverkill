"""Sales tax. Rates are in basis points (1% = 100)."""

RATES = {"standard": 825, "reduced": 250, "exempt": 0}


def tax_for(lines) -> int:
    """lines is an iterable of (tax_class, taxable_cents)."""
    return sum(round(cents * RATES[tax_class] / 10000) for tax_class, cents in lines)
