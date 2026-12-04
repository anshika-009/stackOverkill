import unittest
from datetime import datetime, timezone
from pathlib import Path

from harbor.inventory.ledger import load_events, replay
from harbor.inventory.reservations import OutOfStock, ReservationBook

EVENTS = Path(__file__).resolve().parents[2] / "data" / "stock_events.jsonl"
NOW = datetime(2026, 11, 2, 15, 0, tzinfo=timezone.utc)


class InventorySmokeTests(unittest.TestCase):
    def setUp(self):
        self.stock = replay(load_events(EVENTS))

    def test_rope_count_matches_shelf(self):
        self.assertEqual(self.stock["ROPE-10"]["on_hand"], 30)

    def test_every_delivery_is_booked_in(self):
        self.assertEqual(self.stock["CHART-A1"]["on_hand"], 30)

    def test_failed_hold_leaves_stock_free(self):
        book = ReservationBook(self.stock, lambda: NOW)
        with self.assertRaises(OutOfStock):
            book.reserve("o-1", [("FEND-S", 5), ("LAMP-LED", 500)])
        self.assertEqual(book.available("FEND-S"), 25)


if __name__ == "__main__":
    unittest.main()
