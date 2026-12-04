"""Takes an order from cart to paid."""

import asyncio
import copy
import uuid
from contextlib import AsyncExitStack

from harbor.dispatch.gateway import GatewayTimeout, PaymentDeclined
from harbor.inventory.reservations import OutOfStock

PAYMENT_ATTEMPTS = 3


class OrderConflict(Exception):
    """An order ID was reused for a different cart or coupon."""


class _Submission:
    def __init__(self, order_id, coupon, wanted):
        self.order_id = order_id
        self.coupon = coupon
        self.wanted = wanted
        self.task = None
        self.waiters = 0
        self.payment_started = False
        self.abandoned = False


class DispatchService:
    def __init__(self, quotes, warehouse, gateway):
        self.quotes = quotes
        self.warehouse = warehouse
        self.gateway = gateway
        self._completed = {}
        self._running = {}
        self._sku_locks = {}


    async def place_order(self, order_id, cart, coupon=None) -> dict:
        cart = [(sku, quantity) for sku, quantity in cart]
        wanted = {}
        for sku, quantity in cart:
            wanted[sku] = wanted.get(sku, 0) + quantity

        while True:
            done = self._completed.get(order_id)
            if done is not None:
                self._check_same(done[0], done[1], coupon, wanted)
                return copy.deepcopy(done[2])

            sub = self._running.get(order_id)
            if sub is not None and sub.task.done():
                del self._running[order_id]
                sub = None
            if sub is None:
                break
            if sub.abandoned:
                await asyncio.wait({sub.task})
                continue
            self._check_same(sub.coupon, sub.wanted, coupon, wanted)
            return await self._wait_for(sub)

        quote = self.quotes.quote(cart, coupon)
        sub = _Submission(order_id, coupon, wanted)
        sub.task = asyncio.ensure_future(self._run(sub, quote["total_cents"]))
        self._running[order_id] = sub
        sub.task.add_done_callback(lambda task, s=sub: self._finished(s, task))
        return await self._wait_for(sub)


    @staticmethod
    def _check_same(old_coupon, old_wanted, coupon, wanted):
        if old_coupon != coupon or old_wanted != wanted:
            raise OrderConflict("order ID already used for a different order")

    def _finished(self, sub, task):
        if self._running.get(sub.order_id) is sub:
            del self._running[sub.order_id]
        if not task.cancelled():
            task.exception()

    async def _wait_for(self, sub) -> dict:
        sub.waiters += 1
        try:
            receipt = await asyncio.shield(sub.task)
            return copy.deepcopy(receipt)
        finally:
            sub.waiters -= 1
            if sub.waiters == 0 and not sub.payment_started and not sub.task.done():
                sub.abandoned = True
                sub.task.cancel()

    async def _run(self, sub, total_cents) -> dict:
        order_id = sub.order_id
        try:
            await self._hold(order_id, sub.wanted)
            payment_id = await self._take_payment(sub, total_cents)
        except BaseException:
            await self.warehouse.delete_hold(order_id)
            raise
        await self.warehouse.commit_hold(order_id)
        receipt = {
            "order_id": order_id,
            "payment_id": payment_id,
            "charged_cents": total_cents,
        }
        self._completed[order_id] = (sub.coupon, sub.wanted, receipt)
        return receipt

    def _lock_for(self, sku):
        lock = self._sku_locks.get(sku)
        if lock is None:
            lock = self._sku_locks[sku] = asyncio.Lock()
        return lock

    async def _hold(self, order_id, wanted) -> None:
        async with AsyncExitStack() as stack:
            for sku in sorted(wanted):
                await stack.enter_async_context(self._lock_for(sku))
            for sku in sorted(wanted):
                if wanted[sku] > await self.warehouse.read_available(sku):
                    raise OutOfStock(sku)
            await self.warehouse.write_hold(order_id, wanted)

    async def _take_payment(self, sub, amount_cents) -> str:
        key = f"{sub.order_id}:{uuid.uuid4().hex}"
        for attempt in range(PAYMENT_ATTEMPTS):
            sub.payment_started = True
            try:
                return await self.gateway.charge(key, amount_cents)
            except GatewayTimeout:
                pass
        payment_id = await self.gateway.lookup(key)
        if payment_id is not None:
            return payment_id
        raise GatewayTimeout()