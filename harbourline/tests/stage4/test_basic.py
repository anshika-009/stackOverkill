import unittest
from pathlib import Path

from harbor.checkout.catalog import Catalog
from harbor.checkout.quote import QuoteService
from harbor.returns.provider import RefundGateway, StockDesk
from harbor.returns.service import ReturnsService

CATALOG = Path(__file__).resolve().parents[2] / "data" / "catalog.csv"


class ReturnsSmokeTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.quote = QuoteService(Catalog.from_csv(CATALOG)).quote([("TEA-TIN", 3)])
        self.gateway, self.desk = RefundGateway(), StockDesk()
        self.service = ReturnsService(self.gateway, self.desk, [])
        self.service.record_sale("o-1", "pay-1", self.quote)

    async def test_full_return_in_one_go_restocks(self):
        await self.service.request_return("r-1", "o-1", "TEA-TIN", 3)
        self.assertEqual(self.desk.on_hand["TEA-TIN"], 3)

    async def test_returns_in_pieces_add_up(self):
        refunds = [await self.service.request_return(f"r-{i}", "o-1", "TEA-TIN", 1) for i in range(3)]
        self.assertEqual(sum(r["refund_cents"] for r in refunds), self.quote["total_cents"])


if __name__ == "__main__":
    unittest.main()
