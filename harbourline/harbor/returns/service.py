"""Takes goods back and refunds what was paid for them."""

import uuid

from harbor.checkout.money import round_half_up
from harbor.checkout.tax import tax_for
from harbor.returns.provider import RefundTimeout

REFUND_ATTEMPTS = 3
GIFT_CARD_PREFIX = "GIFT-"


class ReturnError(Exception):
    pass


class RefundPending(Exception):
    """The refund is not confirmed yet. Send the same return again later."""


class ReturnsService:
    def __init__(self, gateway, stock_desk, journal):
        """journal is a list of dicts that survives restarts. Only append to it."""
        self.gateway = gateway
        self.stock_desk = stock_desk
        self.journal = journal

    def _find(self, kind, field, value):
        return next((e for e in self.journal if e["type"] == kind and e[field] == value), None)

    def record_sale(self, order_id, payment_id, quote) -> None:
        if self._find("sale", "order_id", order_id) is None:
            self.journal.append({"type": "sale", "order_id": order_id,
                                 "payment_id": payment_id, "quote": quote})

    def _returned(self, order_id, sku) -> int:
        return sum(e["quantity"] for e in self.journal
                   if e["type"] == "done" and e["order_id"] == order_id and e["sku"] == sku)

    async def request_return(self, return_id, order_id, sku, quantity) -> dict:
        done = self._find("done", "return_id", return_id)
        if done is not None:
            if (done["order_id"], done["sku"], done["quantity"]) != (order_id, sku, quantity):
                raise ReturnError("return ID already used for something else")
            return {"return_id": return_id, "order_id": order_id, "refund_cents": done["amount_cents"]}

        sale = self._find("sale", "order_id", order_id)
        if sale is None:
            raise ReturnError("unknown order")
        lines = [line for line in sale["quote"]["lines"] if line["sku"] == sku]
        if not lines or sku.startswith(GIFT_CARD_PREFIX):
            raise ReturnError("this cannot be returned")
        bought = sum(line["quantity"] for line in lines)
        before = self._returned(order_id, sku)
        if quantity <= 0 or before + quantity > bought:
            raise ReturnError("bad quantity")

        net = sum(line["net_cents"] for line in lines)
        amount = round_half_up(net, bought) * quantity
        amount += tax_for([(lines[0]["tax_class"], amount)])
        if before + quantity == bought:
            amount += sale["quote"]["shipping_cents"]

        await self._send_refund(sale["payment_id"], amount)
        await self.stock_desk.restock(uuid.uuid4().hex, sku, quantity)
        self.journal.append({"type": "done", "return_id": return_id, "order_id": order_id,
                             "sku": sku, "quantity": quantity, "amount_cents": amount})
        return {"return_id": return_id, "order_id": order_id, "refund_cents": amount}

    async def _send_refund(self, payment_id, amount_cents) -> None:
        key = uuid.uuid4().hex
        for _ in range(REFUND_ATTEMPTS):
            try:
                await self.gateway.refund(key, payment_id, amount_cents)
                return
            except RefundTimeout:
                pass
        raise RefundPending(key)
