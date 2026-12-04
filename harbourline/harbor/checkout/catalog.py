"""The product catalog, loaded from the merchandising feed."""

import csv
from dataclasses import dataclass, replace

from harbor.checkout.money import parse_amount


@dataclass(frozen=True)
class Product:
    sku: str
    name: str
    price_cents: int
    tax_class: str


class Catalog:
    def __init__(self, products):
        self._products = {p.sku: p for p in products}
        self.revision = 0
        self.lookups = 0

    @classmethod
    def from_csv(cls, path):
        with open(path, newline="", encoding="utf-8") as handle:
            return cls(
                Product(row["sku"], row["name"], parse_amount(row["price"]), row["tax_class"])
                for row in csv.DictReader(handle)
            )

    def get(self, sku: str) -> Product:
        self.lookups += 1
        return self._products[sku]

    def set_price(self, sku: str, price_cents: int) -> None:
        self._products[sku] = replace(self._products[sku], price_cents=price_cents)
        self.revision += 1
