"""Tools agents can call. Each tool set lists exactly what one role may use."""

from decimal import Decimal

from cartridge_agents.catalog import CatalogStore, Product


def _summary(p: Product) -> dict:
    return {"productId": p.product_id, "name": p.name, "price": str(p.price), "stock": p.stock,
            "subCategory": p.sub_category, "description": p.description}


def search_products(store: CatalogStore, text=None, max_price=None, sub_category=None):
    max_price = Decimal(str(max_price)) if max_price is not None else None
    return [_summary(p) for p in store.search(text=text, max_price=max_price, sub_category=sub_category)][:10]


def get_product(store: CatalogStore, product_id):
    p = store.get(int(product_id))
    return _summary(p) if p else {"error": "No product with that id."}


def _schema(name, description, properties, required=()):
    return {"type": "function", "function": {"name": name, "description": description, "parameters": {
        "type": "object", "properties": properties, "required": list(required)}}}


# Read only. Customer agents get nothing that can change the store.
CUSTOMER_TOOLS = {
    "search_products": (search_products, _schema(
        "search_products", "Search the Cartridge catalog. Returns up to 10 products.",
        {"text": {"type": "string", "description": "Words to match in the name or description"},
         "max_price": {"type": "number"},
         "sub_category": {"type": "string", "description": "For example RPG, Shooter, Racing, Controller"}})),
    "get_product": (get_product, _schema(
        "get_product", "Get one product by its id.",
        {"product_id": {"type": "integer"}}, required=["product_id"])),
}


def call_tool(tools: dict, store: CatalogStore, name: str, args: dict):
    """Run a tool from the given set. A tool outside the set is refused, never called."""
    if name not in tools:
        return {"error": f"Tool {name} is not available."}
    try:
        return tools[name][0](store, **args)
    except (TypeError, ValueError, ArithmeticError):
        return {"error": f"Bad arguments for {name}."}
