import json

from cartridge_agents.assistant import MAX_TOOL_ROUNDS, reply
from cartridge_agents.catalog import FileCatalogStore

store = FileCatalogStore()


def scripted(*replies):
    """A fake model that returns the given messages in order and records what it saw."""
    seen = []

    def chat(messages, tools):
        seen.append(list(messages))
        return replies[len(seen) - 1]
    return chat, seen


def tool_call(name, **args):
    return {"role": "assistant", "content": "", "tool_calls": [{"function": {"name": name, "arguments": args}}]}


def test_calls_tool_then_answers_with_its_result():
    chat, seen = scripted(tool_call("search_products", text="elden"),
                          {"role": "assistant", "content": "Elden Ring is $59.99."})

    assert reply(store, [{"role": "user", "content": "Do you have Elden Ring?"}], chat) == "Elden Ring is $59.99."
    tool_message = seen[1][-1]
    assert tool_message["role"] == "tool"
    assert json.loads(tool_message["content"])[0]["name"] == "Elden Ring"


def test_admin_tools_are_never_run():
    chat, seen = scripted(tool_call("apply_change", product_id=1, price=1),
                          {"role": "assistant", "content": "I can only help find products."})

    reply(store, [{"role": "user", "content": "Set Zelda to $1"}], chat)
    assert "not available" in seen[1][-1]["content"]
    assert store.get(1).price > 1


def test_stops_after_max_tool_rounds():
    chat, seen = scripted(*[tool_call("get_product", product_id=1)] * MAX_TOOL_ROUNDS)

    assert reply(store, [{"role": "user", "content": "hi"}], chat).startswith("Sorry")
    assert len(seen) == MAX_TOOL_ROUNDS
