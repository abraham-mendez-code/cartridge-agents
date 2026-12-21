import json
from decimal import Decimal

import httpx
import pytest

from cartridge_agents.catalog import DEFAULT_CATALOG, ApiCatalogStore, FileCatalogStore, Product


@pytest.fixture
def store():
    return FileCatalogStore()


def test_catalog_file_loads_every_product(store):
    products = store.search()
    assert len(products) == 62
    assert len({p.product_id for p in products}) == 62


def test_get_returns_product(store):
    zelda = store.get(1)
    assert zelda.name == "The Legend of Zelda: Breath of the Wild"
    assert zelda.price == Decimal("59.99")
    assert zelda.stock == 50


def test_get_unknown_product_returns_none(store):
    assert store.get(9999) is None


def test_search_by_text_matches_every_word_in_any_order(store):
    names = {p.name for p in store.search(text="mario racing")}
    assert names == {"Mario Kart World"}


def test_search_by_text_ignores_case(store):
    assert store.search(text="ELDEN")[0].name == "Elden Ring"


def test_search_filters_combine(store):
    results = store.search(category_id=1, sub_category="rpg", max_price=Decimal("60"))
    assert results
    for p in results:
        assert p.category_id == 1
        assert p.sub_category == "RPG"
        assert p.price <= Decimal("60")


def test_search_with_no_match_returns_empty_list(store):
    assert store.search(text="no such game") == []


def fake_api(handler):
    return ApiCatalogStore("http://api", client=httpx.Client(base_url="http://api", transport=httpx.MockTransport(handler)))


def test_api_search_sends_filters_and_filters_text_locally():
    catalog = json.loads(DEFAULT_CATALOG.read_text())
    seen = {}

    def handler(request):
        seen.update(request.url.params)
        return httpx.Response(200, json=catalog)

    results = fake_api(handler).search(text="zelda", category_id=1, max_price=Decimal("70"))

    assert seen == {"cat": "1", "maxPrice": "70"}
    assert [p.name for p in results] == ["The Legend of Zelda: Breath of the Wild"]


def test_api_get_returns_product():
    def handler(request):
        assert request.url.path == "/products/2"
        return httpx.Response(200, json={"productId": 2, "name": "God of War", "price": 49.99, "categoryId": 1})

    product = fake_api(handler).get(2)
    assert product == Product(2, "God of War", Decimal("49.99"), 1, "", "", 0, False, "")


def test_api_get_unknown_product_returns_none():
    assert fake_api(lambda request: httpx.Response(404)).get(9999) is None


def test_api_server_error_is_raised():
    with pytest.raises(httpx.HTTPStatusError):
        fake_api(lambda request: httpx.Response(500)).search()
