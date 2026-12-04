"""Stand-ins for the refund provider and the stock desk. They behave like the real ones.

This file is provided as a reference. Do not edit it.
"""

import asyncio


class RefundTimeout(Exception):
    """No reply. The refund may or may not have been made."""


class RefundGateway:
    def __init__(self, script=()):
        # Each entry decides one call: "ok", "lost_request" or "lost_reply".
        self.script = list(script)
        self.results = {}
        self.refunds = []

    async def refund(self, key: str, payment_id: str, amount_cents: int) -> str:
        if amount_cents <= 0:
            raise ValueError("the provider rejects refunds of zero or less")
        await asyncio.sleep(0)
        outcome = self.script.pop(0) if self.script else "ok"
        if outcome == "lost_request":
            raise RefundTimeout()
        if key not in self.results:
            self.refunds.append((key, payment_id, amount_cents))
            self.results[key] = f"ref-{len(self.refunds)}"
        if outcome == "lost_reply":
            raise RefundTimeout()
        return self.results[key]

    async def lookup(self, key: str):
        """The refund id made under this key, or None."""
        await asyncio.sleep(0)
        return self.results.get(key)


class StockDesk:
    """Puts returned goods back on the shelf. Repeating a key changes nothing."""

    def __init__(self):
        self.on_hand = {}
        self.seen = set()

    async def restock(self, key: str, sku: str, quantity: int) -> None:
        await asyncio.sleep(0)
        if key not in self.seen:
            self.seen.add(key)
            self.on_hand[sku] = self.on_hand.get(sku, 0) + quantity
        await asyncio.sleep(0)
