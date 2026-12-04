"""A stand-in for the payment provider. It behaves like the real one.

This file is provided as a reference and is replaced during grading.
"""

import asyncio


class GatewayTimeout(Exception):
    """No reply. The payment may or may not have been taken."""


class PaymentDeclined(Exception):
    pass


class PaymentGateway:
    def __init__(self, script=()):
        # Each entry decides one call: "ok", "lost_request", "lost_reply" or "decline".
        self.script = list(script)
        self.results = {}
        self.charges = []

    async def charge(self, key: str, amount_cents: int) -> str:
        await asyncio.sleep(0)
        outcome = self.script.pop(0) if self.script else "ok"
        if outcome == "lost_request":
            raise GatewayTimeout()
        if key not in self.results:
            if outcome == "decline":
                self.results[key] = None
            else:
                self.charges.append((key, amount_cents))
                self.results[key] = f"pay-{len(self.charges)}"
        if outcome == "lost_reply":
            raise GatewayTimeout()
        if self.results[key] is None:
            raise PaymentDeclined()
        return self.results[key]

    async def lookup(self, key: str):
        """The payment id taken under this key, or None."""
        await asyncio.sleep(0)
        return self.results.get(key)
