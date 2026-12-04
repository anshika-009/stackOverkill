"""Client for the warehouse database. Every call is a network round trip.

The database only stores what it is told. It does not check stock levels.
This file is provided as a reference and is replaced during grading.
"""

import asyncio


class Warehouse:
    def __init__(self, stock):
        """stock is the output of harbor.inventory.ledger.replay."""
        self.on_hand = {sku: record["on_hand"] for sku, record in stock.items()}
        self.holds = {}

    async def _round_trip(self, *skus):
        await asyncio.sleep(0)

    async def read_available(self, sku: str) -> int:
        await self._round_trip(sku)
        held = sum(lines.get(sku, 0) for lines in self.holds.values())
        available = self.on_hand.get(sku, 0) - held
        await self._round_trip(sku)
        return available

    async def write_hold(self, order_id: str, lines: dict) -> None:
        await self._round_trip(*lines)
        self.holds[order_id] = dict(lines)

    async def delete_hold(self, order_id: str) -> None:
        self.holds.pop(order_id, None)

    async def commit_hold(self, order_id: str) -> None:
        await asyncio.sleep(0)
        for sku, quantity in self.holds.pop(order_id).items():
            self.on_hand[sku] -= quantity
