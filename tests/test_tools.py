from cartridge_agents.catalog import FileCatalogStore
from cartridge_agents.tools import CUSTOMER_TOOLS, call_tool

store = FileCatalogStore()


def test_search_products_returns_matches():
    results = call_tool(CUSTOMER_TOOLS, store, "search_products", {"text": "elden"})
    assert [r["name"] for r in results] == ["Elden Ring"]
    assert results[0]["price"] == "59.99"


def test_search_products_caps_results_at_10():
    assert len(call_tool(CUSTOMER_TOOLS, store, "search_products", {})) == 10


def test_get_product():
    assert call_tool(CUSTOMER_TOOLS, store, "get_product", {"product_id": 2})["name"] == "God of War"
    assert "error" in call_tool(CUSTOMER_TOOLS, store, "get_product", {"product_id": 9999})


def test_tool_outside_the_set_is_refused():
    assert call_tool(CUSTOMER_TOOLS, store, "apply_change", {}) == {"error": "Tool apply_change is not available."}


def test_bad_arguments_return_an_error():
    assert "error" in call_tool(CUSTOMER_TOOLS, store, "get_product", {"product_id": "abc"})
    assert "error" in call_tool(CUSTOMER_TOOLS, store, "search_products", {"price": 5})
