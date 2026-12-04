import asyncio
import unittest
from pathlib import Path

from harbor.checkout.catalog import Catalog
from harbor.checkout.quote import QuoteService
from harbor.dispatch.gateway import PaymentGateway
from harbor.dispatch.service import DispatchService
from harbor.dispatch.warehouse import Warehouse

CATALOG = Path(__file__).resolve().parents[2] / "data" / "catalog.csv"


def build(script=(), lamps=5):
    quotes = QuoteService(Catalog.from_csv(CATALOG))
    warehouse = Warehouse({"LAMP-LED": {"on_hand": lamps}})
    gateway = PaymentGateway(script)
    return DispatchService(quotes, warehouse, gateway), warehouse, gateway


class DispatchSmokeTests(unittest.IsolatedAsyncioTestCase):
    async def test_order_succeeds(self):
        service, warehouse, gateway = build()
        await service.place_order("o-1", [("LAMP-LED", 1)])
        self.assertEqual(warehouse.on_hand["LAMP-LED"], 4)
        self.assertEqual(len(gateway.charges), 1)

    async def test_lost_reply_charges_once(self):
        service, _, gateway = build(["lost_reply"])
        await service.place_order("o-1", [("LAMP-LED", 1)])
        self.assertEqual(len(gateway.charges), 1)

    async def test_coupon_price_is_charged(self):
        service, _, gateway = build()
        await service.place_order("o-1", [("LAMP-LED", 2)], "HARBOUR10")
        expected = service.quotes.quote([("LAMP-LED", 2)], "HARBOUR10")["total_cents"]
        self.assertEqual(gateway.charges[0][1], expected)

    async def test_two_buyers_one_lamp(self):
        service, warehouse, _ = build(lamps=1)
        await asyncio.gather(
            service.place_order("o-1", [("LAMP-LED", 1)]),
            service.place_order("o-2", [("LAMP-LED", 1)]),
            return_exceptions=True,
        )
        self.assertEqual(warehouse.on_hand["LAMP-LED"], 0)


if __name__ == "__main__":
    unittest.main()
