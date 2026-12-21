"""The shopping assistant: a customer facing agent with read only catalog tools."""

import json
import os

import httpx

from cartridge_agents.catalog import CatalogStore
from cartridge_agents.tools import CUSTOMER_TOOLS, call_tool

OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434")
MODEL = os.environ.get("CARTRIDGE_MODEL", "qwen3:8b")
MAX_TOOL_ROUNDS = 5

SYSTEM_PROMPT = """You are the shopping assistant for Cartridge, a video game store.
Help customers find games and gear from the Cartridge catalog.
Always use the tools to look up products. Only recommend products the tools return, with their real price.
If nothing matches, say so. Never make up products, prices or stock.
You can't change prices, stock, carts or orders. If asked, say you can only help find products.
Only talk about Cartridge products and gaming. Keep answers short."""


def ollama_chat(messages: list[dict], tools: list[dict]) -> dict:
    """One call to a local Ollama model. Returns the assistant message."""
    response = httpx.post(f"{OLLAMA_URL}/api/chat", timeout=120,
                          json={"model": MODEL, "messages": messages, "tools": tools, "stream": False})
    response.raise_for_status()
    return response.json()["message"]


def reply(store: CatalogStore, conversation: list[dict], chat=ollama_chat) -> str:
    """Answer the last customer message. conversation is a list of {role, content}."""
    messages = [{"role": "system", "content": SYSTEM_PROMPT}, *conversation]
    schemas = [schema for _, schema in CUSTOMER_TOOLS.values()]
    for _ in range(MAX_TOOL_ROUNDS):
        message = chat(messages, schemas)
        messages.append(message)
        calls = message.get("tool_calls") or []
        if not calls:
            return message.get("content", "")
        for call in calls:
            name = call["function"]["name"]
            args = call["function"].get("arguments") or {}
            if isinstance(args, str):
                args = json.loads(args or "{}")
            result = call_tool(CUSTOMER_TOOLS, store, name, args)
            messages.append({"role": "tool", "tool_name": name, "content": json.dumps(result)})
    return "Sorry, I couldn't finish looking that up. Please try asking another way."
