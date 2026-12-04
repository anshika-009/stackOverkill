"""Takes an order from cart to paid."""

import copy
import uuid

from harbor.dispatch.gateway import GatewayTimeout, PaymentDeclined
from harbor.inventory.reservations import OutOfStock

PAYMENT_ATTEMPTS = 3


class OrderConflict(Exception):
    """An order ID was reused for a different cart or coupon."""


class DispatchService:
    def __init__(self, quotes, warehouse, gateway):
        self.quotes = quotes
        self.warehouse = warehouse
        self.gateway = gateway
        self._completed = {}

    async def place_order(self, order_id, cart, coupon=None) -> dict:
        if order_id in self._completed:
            return copy.deepcopy(self._completed[order_id])

        quote = self.quotes.quote(cart)
        wanted = {}
        for sku, quantity in cart:
            wanted[sku] = wanted.get(sku, 0) + quantity

        await self._hold(order_id, wanted)
        try:
            payment_id = await self._take_payment(order_id, quote["total_cents"])
        except PaymentDeclined:
            await self.warehouse.delete_hold(order_id)
            raise
        await self.warehouse.commit_hold(order_id)

        receipt = {
            "order_id": order_id,
            "payment_id": payment_id,
            "charged_cents": quote["total_cents"],
        }
        self._completed[order_id] = receipt
        return copy.deepcopy(receipt)

    async def _hold(self, order_id, wanted) -> None:
        for sku, quantity in wanted.items():
            if quantity > await self.warehouse.read_available(sku):
                raise OutOfStock(sku)
        await self.warehouse.write_hold(order_id, wanted)

    async def _take_payment(self, order_id, amount_cents) -> str:
        for attempt in range(PAYMENT_ATTEMPTS):
            key = f"{order_id}:{uuid.uuid4().hex}"
            try:
                return await self.gateway.charge(key, amount_cents)
            except GatewayTimeout:
                if attempt == PAYMENT_ATTEMPTS - 1:
                    raise
