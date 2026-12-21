"""Read the Cartridge product catalog.

Agents only use the CatalogStore interface. FileCatalogStore reads a local JSON copy of the
catalog and ApiCatalogStore calls cartridge-api, so the data source can change without
touching the agents.
"""

import json
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from typing import Protocol

import httpx

DEFAULT_CATALOG = Path(__file__).resolve().parent.parent / "data" / "catalog.json"


@dataclass(frozen=True)
class Product:
    """A product, using the same fields cartridge-api returns."""

    product_id: int
    name: str
    price: Decimal
    category_id: int
    description: str
    sub_category: str
    stock: int
    featured: bool
    image_url: str

    @classmethod
    def from_api(cls, data: dict) -> "Product":
        return cls(
            product_id=data["productId"],
            name=data["name"],
            price=Decimal(str(data["price"])),
            category_id=data["categoryId"],
            description=data.get("description") or "",
            sub_category=data.get("subCategory") or "",
            stock=data.get("stock") or 0,
            featured=bool(data.get("featured")),
            image_url=data.get("imageUrl") or "",
        )


class CatalogStore(Protocol):
    def search(
        self,
        text: str | None = None,
        category_id: int | None = None,
        min_price: Decimal | None = None,
        max_price: Decimal | None = None,
        sub_category: str | None = None,
    ) -> list[Product]:
        """Products matching every filter given. Text must match every word, in any order."""
        ...

    def get(self, product_id: int) -> Product | None:
        """One product, or None if it doesn't exist."""
        ...


def _matches_text(product: Product, text: str | None) -> bool:
    if not text:
        return True
    haystack = f"{product.name} {product.description} {product.sub_category}".lower()
    return all(word in haystack for word in text.lower().split())


class FileCatalogStore:
    """Catalog read from a JSON file shaped like the GET /products response."""

    def __init__(self, path: Path = DEFAULT_CATALOG):
        with open(path, encoding="utf-8") as f:
            self._products = [Product.from_api(p) for p in json.load(f)]

    def search(self, text=None, category_id=None, min_price=None, max_price=None, sub_category=None):
        return [
            p
            for p in self._products
            if (category_id is None or p.category_id == category_id)
            and (min_price is None or p.price >= min_price)
            and (max_price is None or p.price <= max_price)
            and (sub_category is None or p.sub_category.lower() == sub_category.lower())
            and _matches_text(p, text)
        ]

    def get(self, product_id):
        return next((p for p in self._products if p.product_id == product_id), None)


class ApiCatalogStore:
    """Catalog read from cartridge-api. GET /products and GET /products/{id} need no login."""

    def __init__(self, base_url: str, client: httpx.Client | None = None):
        self._client = client or httpx.Client(base_url=base_url, timeout=10)

    def search(self, text=None, category_id=None, min_price=None, max_price=None, sub_category=None):
        params = {
            "cat": category_id,
            "minPrice": min_price,
            "maxPrice": max_price,
            "subCategory": sub_category,
        }
        params = {k: str(v) for k, v in params.items() if v is not None}
        response = self._client.get("/products", params=params)
        response.raise_for_status()
        # The API has no text search, so text is filtered here.
        products = [Product.from_api(p) for p in response.json()]
        return [p for p in products if _matches_text(p, text)]

    def get(self, product_id):
        response = self._client.get(f"/products/{product_id}")
        if response.status_code == 404:
            return None
        response.raise_for_status()
        return Product.from_api(response.json())
