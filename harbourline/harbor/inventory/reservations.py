"""Holds stock for a customer while they pay."""

import copy
from datetime import timedelta, timezone

HOLD_TIME = timedelta(minutes=15)


class OutOfStock(Exception):
    pass


class ReservationError(Exception):
    pass


class ReservationBook:
    def __init__(self, stock, clock):
        """stock is the output of ledger.replay; clock() returns an aware datetime."""
        self._stock = dict(stock)
        self._clock = clock
        self._holds = {}

    def _now(self):
        return self._clock().astimezone(timezone.utc)

    def _purge(self):
        now = self._now()
        for order_id in [o for o, h in self._holds.items() if now > h["expires_at"]]:
            del self._holds[order_id]

    def _held(self, sku) -> int:
        return sum(hold["lines"].get(sku, 0) for hold in self._holds.values())

    def available(self, sku) -> int:
        self._purge()
        on_hand = self._stock.get(sku, {}).get("on_hand", 0)
        return max(on_hand - self._held(sku), 0)

    def reserve(self, order_id, lines) -> None:
        """lines is a list of (sku, quantity) pairs."""
        self._purge()
        wanted = {}
        for sku, quantity in lines:
            if quantity <= 0:
                raise ValueError("quantity must be positive")
            wanted[sku] = wanted.get(sku, 0) + quantity
        if order_id in self._holds:
            if self._holds[order_id]["lines"] == wanted:
                return
            raise ReservationError("order already holds different stock")
        held = {}
        for sku, quantity in lines:
            if held.get(sku, 0) + quantity > self.available(sku):
                raise OutOfStock(sku)
            held[sku] = held.get(sku, 0) + quantity
        self._holds[order_id] = {"lines": held, "expires_at": self._now() + HOLD_TIME}

    def release(self, order_id) -> None:
        self._holds.pop(order_id, None)

    def commit(self, order_id) -> None:
        self._purge()
        hold = self._holds.pop(order_id, None)
        if hold is None:
            raise ReservationError("no active hold for this order")
        for sku, quantity in hold["lines"].items():
            self._stock[sku]["on_hand"] -= quantity

    def snapshot(self) -> dict:
        return copy.deepcopy(self._stock)