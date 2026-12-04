"""Takes goods back and refunds what was paid for them."""

import asyncio
import copy

from harbor.checkout.money import round_half_up
from harbor.checkout.tax import tax_for
from harbor.returns.provider import RefundTimeout

REFUND_ATTEMPTS = 3
GIFT_CARD_PREFIX = "GIFT-"


class ReturnError(Exception):
    pass


class RefundPending(Exception):
    """The refund is not confirmed yet. Send the same return again later."""


def _allocate(total_cents, weights):
    """Split total_cents in proportion to weights: round down, then give the spare
    cents one each to the largest lost fractions (earlier entry wins a tie)."""
    weight_sum = sum(weights)
    if weight_sum == 0:
        return [0 for _ in weights]
    shares = [total_cents * w // weight_sum for w in weights]
    remainders = [total_cents * w % weight_sum for w in weights]
    spare = total_cents - sum(shares)
    order = sorted(range(len(weights)), key=lambda i: (-remainders[i], i))
    for i in order[:spare]:
        shares[i] += 1
    return shares


class ReturnsService:
    def __init__(self, gateway, stock_desk, journal):
        """journal is a list of dicts that survives restarts. Only append to it."""
        self.gateway = gateway
        self.stock_desk = stock_desk
        self.journal = journal
        self._inflight = {}

    def _find(self, kind, field, value):
        return next((e for e in self.journal if e["type"] == kind and e[field] == value), None)

    def record_sale(self, order_id, payment_id, quote) -> None:
        if self._find("sale", "order_id", order_id) is None:
            # Keep a private copy: later changes by the caller must not matter.
            self.journal.append({"type": "sale", "order_id": order_id,
                                 "payment_id": payment_id, "quote": copy.deepcopy(quote)})

    def _claimed(self, order_id, sku=None) -> int:
        return sum(e["quantity"] for e in self.journal
                   if e["type"] == "claim" and e["order_id"] == order_id
                   and (sku is None or e["sku"] == sku))

    @staticmethod
    def _paid_amounts(quote):
        """{sku: (paid_cents, quantity)} for every returnable product, in cart order."""
        products = {}
        for line in quote["lines"]:
            if line["sku"].startswith(GIFT_CARD_PREFIX):
                continue
            p = products.setdefault(line["sku"], {"tax_class": line["tax_class"],
                                                  "net": 0, "quantity": 0})
            p["net"] += line["net_cents"]
            p["quantity"] += line["quantity"]

        class_net = {}
        for line in quote["lines"]:
            class_net[line["tax_class"]] = class_net.get(line["tax_class"], 0) + line["net_cents"]

        result = {}
        for tax_class, net in class_net.items():
            skus = [s for s, p in products.items() if p["tax_class"] == tax_class]
            if not skus:
                continue
            class_tax = tax_for([(tax_class, net)])
            shares = _allocate(class_tax, [products[s]["net"] for s in skus])
            for s, share in zip(skus, shares):
                result[s] = share
        return {s: (p["net"] + result.get(s, 0), p["quantity"]) for s, p in products.items()}

    async def request_return(self, return_id, order_id, sku, quantity) -> dict:
        # Everything up to the task below runs without awaiting, so a claim is atomic.
        claim = self._find("claim", "return_id", return_id)
        if claim is not None:
            if (claim["order_id"], claim["sku"], claim["quantity"]) != (order_id, sku, quantity):
                raise ReturnError("return ID already used for something else")
        else:
            claim = self._make_claim(return_id, order_id, sku, quantity)

        done = self._find("done", "return_id", return_id)
        if done is not None:
            return {"return_id": return_id, "order_id": order_id,
                    "refund_cents": done["amount_cents"]}

        task = self._inflight.get(return_id)
        if task is None:
            task = asyncio.ensure_future(self._complete(claim))
            self._inflight[return_id] = task
            task.add_done_callback(lambda t, r=return_id: self._finished(r, t))
        # The work runs on its own; a cancelled caller sees the cancellation, the return goes on.
        return await asyncio.shield(task)

    def _finished(self, return_id, task):
        if self._inflight.get(return_id) is task:
            del self._inflight[return_id]
        if not task.cancelled():
            task.exception()  # mark as retrieved

    def _make_claim(self, return_id, order_id, sku, quantity):
        sale = self._find("sale", "order_id", order_id)
        if sale is None:
            raise ReturnError("unknown order")
        quote = sale["quote"]
        if sku.startswith(GIFT_CARD_PREFIX):
            raise ReturnError("this cannot be returned")
        paid = self._paid_amounts(quote)
        if sku not in paid:
            raise ReturnError("this cannot be returned")
        total_paid, bought = paid[sku]
        before = self._claimed(order_id, sku)
        if (not isinstance(quantity, int) or quantity <= 0
                or before + quantity > bought):
            raise ReturnError("bad quantity")

        amount = (round_half_up(total_paid * (before + quantity), bought)
                  - round_half_up(total_paid * before, bought))
        goods_bought = sum(q for _, q in paid.values())
        if self._claimed(order_id) + quantity == goods_bought:
            amount += quote["shipping_cents"]

        claim = {"type": "claim", "return_id": return_id, "order_id": order_id,
                 "payment_id": sale["payment_id"], "sku": sku, "quantity": quantity,
                 "amount_cents": amount}
        self.journal.append(claim)
        return claim

    async def _complete(self, claim) -> dict:
        return_id = claim["return_id"]
        amount = claim["amount_cents"]
        if amount > 0 and self._find("refunded", "return_id", return_id) is None:
            await self._send_refund(f"refund:{return_id}", claim["payment_id"], amount)
            if self._find("refunded", "return_id", return_id) is None:
                self.journal.append({"type": "refunded", "return_id": return_id})
        await self.stock_desk.restock(f"restock:{return_id}", claim["sku"], claim["quantity"])
        if self._find("done", "return_id", return_id) is None:
            self.journal.append({"type": "done", "return_id": return_id,
                                 "order_id": claim["order_id"], "sku": claim["sku"],
                                 "quantity": claim["quantity"], "amount_cents": amount})
        return {"return_id": return_id, "order_id": claim["order_id"], "refund_cents": amount}

    async def _send_refund(self, key, payment_id, amount_cents) -> None:
        for _ in range(REFUND_ATTEMPTS):
            try:
                await self.gateway.refund(key, payment_id, amount_cents)
                return
            except RefundTimeout:
                pass
        try:
            if await self.gateway.lookup(key) is not None:
                return
        except RefundTimeout:
            pass
        raise RefundPending(key)