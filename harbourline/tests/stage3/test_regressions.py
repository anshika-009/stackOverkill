import asyncio
import unittest
from pathlib import Path

from harbor.checkout.catalog import Catalog
from harbor.checkout.quote import QuoteService
from harbor.dispatch.gateway import GatewayTimeout, PaymentDeclined, PaymentGateway
from harbor.dispatch.service import DispatchService, OrderConflict
from harbor.dispatch.warehouse import Warehouse
from harbor.inventory.reservations import OutOfStock

CATALOG = Path(__file__).resolve().parents[2] / "data" / "catalog.csv"


def build(script=(), stock=None, gateway=None):
    quotes = QuoteService(Catalog.from_csv(CATALOG))
    warehouse = Warehouse(stock or {"LAMP-LED": {"on_hand": 5}, "ROPE-10": {"on_hand": 5}})
    gateway = gateway or PaymentGateway(script)
    return DispatchService(quotes, warehouse, gateway), warehouse, gateway


class SlowGateway(PaymentGateway):
    async def charge(self, key, amount_cents):
        await asyncio.sleep(0.05)
        return await super().charge(key, amount_cents)


class RegressionTests(unittest.IsolatedAsyncioTestCase):
    async def test_retries_use_one_key(self):
        service, _, gateway = build(["lost_request", "lost_reply"])
        await service.place_order("o-1", [("LAMP-LED", 1)])
        self.assertEqual(len(gateway.charges), 1)

    async def test_final_timeout_checks_lookup(self):
        service, warehouse, gateway = build(["lost_request", "lost_request", "lost_reply"])
        receipt = await service.place_order("o-1", [("LAMP-LED", 1)])
        self.assertEqual(receipt["payment_id"], "pay-1")
        self.assertEqual(warehouse.on_hand["LAMP-LED"], 4)

    async def test_oversell_many_buyers(self):
        service, warehouse, _ = build(stock={"LAMP-LED": {"on_hand": 3}})
        results = await asyncio.gather(
            *[service.place_order(f"o-{i}", [("LAMP-LED", 1)]) for i in range(10)],
            return_exceptions=True,
        )
        self.assertEqual(warehouse.on_hand["LAMP-LED"], 0)
        self.assertEqual(sum(isinstance(r, OutOfStock) for r in results), 7)

    async def test_split_lines_same_product(self):
        service, _, _ = build(stock={"LAMP-LED": {"on_hand": 3}})
        with self.assertRaises(OutOfStock):
            await service.place_order("o-1", [("LAMP-LED", 2), ("LAMP-LED", 2)])

    async def test_timeout_and_decline_release_stock(self):
        service, warehouse, _ = build(["lost_request"] * 3)
        with self.assertRaises(GatewayTimeout):
            await service.place_order("o-1", [("LAMP-LED", 1)])
        self.assertEqual(warehouse.holds, {})
        service, warehouse, _ = build(["decline"])
        with self.assertRaises(PaymentDeclined):
            await service.place_order("o-2", [("LAMP-LED", 1)])
        self.assertEqual(warehouse.holds, {})
        await service.place_order("o-2", [("LAMP-LED", 1)])

    async def test_no_deadlock_opposite_cart_order(self):
        service, _, _ = build()
        await asyncio.wait_for(
            asyncio.gather(
                *[
                    service.place_order(f"a{i}", [("LAMP-LED", 1), ("ROPE-10", 1)])
                    if i % 2
                    else service.place_order(f"b{i}", [("ROPE-10", 1), ("LAMP-LED", 1)])
                    for i in range(4)
                ]
            ),
            2,
        )

    async def test_disjoint_orders_do_not_wait(self):
        service, _, _ = build(gateway=SlowGateway())
        start = asyncio.get_running_loop().time()
        await asyncio.gather(
            service.place_order("o-1", [("LAMP-LED", 1)]),
            service.place_order("o-2", [("ROPE-10", 1)]),
        )
        self.assertLess(asyncio.get_running_loop().time() - start, 0.09)

    async def test_repeat_calls_same_receipt(self):
        service, warehouse, gateway = build(gateway=SlowGateway())
        r = await asyncio.gather(*[service.place_order("o-1", [("LAMP-LED", 1)]) for _ in range(3)])
        r.append(await service.place_order("o-1", [("LAMP-LED", 1)]))
        self.assertEqual(len(gateway.charges), 1)
        self.assertEqual(warehouse.on_hand["LAMP-LED"], 4)
        self.assertTrue(all(x == r[0] for x in r))
        r[0]["charged_cents"] = 0
        self.assertNotEqual((await service.place_order("o-1", [("LAMP-LED", 1)]))["charged_cents"], 0)

    async def test_conflicts(self):
        service, warehouse, _ = build(gateway=SlowGateway())
        task = asyncio.create_task(service.place_order("o-1", [("LAMP-LED", 1)]))
        await asyncio.sleep(0.01)
        with self.assertRaises(OrderConflict):
            await service.place_order("o-1", [("LAMP-LED", 2)])
        with self.assertRaises(OrderConflict):
            await service.place_order("o-1", [("LAMP-LED", 1)], "HARBOUR10")
        await task
        with self.assertRaises(OrderConflict):
            await service.place_order("o-1", [("ROPE-10", 1)])
        self.assertEqual(warehouse.on_hand["LAMP-LED"], 4)

    async def test_cancel_before_payment_abandons(self):
        service, warehouse, gateway = build()
        task = asyncio.create_task(service.place_order("o-1", [("LAMP-LED", 1)]))
        await asyncio.sleep(0)
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        await asyncio.sleep(0.01)
        self.assertEqual((gateway.charges, warehouse.holds), ([], {}))
        await service.place_order("o-1", [("LAMP-LED", 1)])

    async def test_cancel_one_of_many_keeps_others(self):
        service, _, gateway = build(gateway=SlowGateway())
        a = asyncio.create_task(service.place_order("o-1", [("LAMP-LED", 1)]))
        b = asyncio.create_task(service.place_order("o-1", [("LAMP-LED", 1)]))
        await asyncio.sleep(0.01)
        a.cancel()
        self.assertEqual((await b)["order_id"], "o-1")
        self.assertEqual(len(gateway.charges), 1)

    async def test_cancel_after_payment_started_completes(self):
        service, warehouse, gateway = build(gateway=SlowGateway())
        task = asyncio.create_task(service.place_order("o-1", [("LAMP-LED", 1)]))
        await asyncio.sleep(0.01)
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        await asyncio.sleep(0.1)
        self.assertEqual(len(gateway.charges), 1)
        self.assertEqual(warehouse.on_hand["LAMP-LED"], 4)
        self.assertEqual((await service.place_order("o-1", [("LAMP-LED", 1)]))["order_id"], "o-1")
        self.assertEqual(len(gateway.charges), 1)


if __name__ == "__main__":
    unittest.main()