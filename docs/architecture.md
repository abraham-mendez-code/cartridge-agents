# Architecture

Cartridge Agents adds AI agents to the Cartridge video game store. Some agents help customers (a shopping assistant). Others run the back office (the Restock Crew). Both kinds are built from the same parts so a new agent is mostly a new prompt and a list of tools.

## Goals

* Customers and admins can both use agents, each with only the powers their role allows.
* `cartridge-api` stays the single source of truth. Agents never touch the database directly.
* Parts can be swapped: sample files or the real API, a local model or a hosted one.
* Nothing changes in the store without a check, and every run is logged.

## Layers

```
cartridge-web     customer chat panel   |   admin page (Restock Crew)
                          |
cartridge-agents  agent service: runs an agent, picks its tool set from who is asking
                  agents   shopping assistant, stock planner, pricer, checker
                  tools    search catalog, get product, read sales, propose change, apply change
                  rules    store rules as plain code, no model
                  store    file version (sample data) | API version (cartridge-api)
                  models   provider interface: Ollama now, hosted model later
                          |
cartridge-api     source of truth, enforces roles (ROLE_USER, ROLE_ADMIN)
```

## Design rules

1. **Workflows before free agents.** Use the simplest pattern that works. The shopping assistant is one agent with a few tools. The Restock Crew is a fixed chain (Planner, Pricer, Checker) written in code, not agents deciding among themselves who goes next.
2. **Tool sets by role.** Each agent is set up with the exact tools it may call. Customer agents get read only tools. Only admin agents can propose or apply changes, and apply change only accepts a proposal the Checker approved.
3. **Calls run as the person who asked.** When a customer talks to an agent, tool calls to `cartridge-api` use that customer's own login token, so the API's existing role checks apply even if the model tries something it should not. The Restock Crew uses its own admin account. Tokens live in tool code only and are never shown to the model or written to logs.
4. **Rules are code.** Limits like "no price below cost" and "no change bigger than 20%" are plain functions with unit tests. Later the API can enforce the same limits so no client can get around them.
5. **Swappable parts behind small interfaces.** The store and the model provider are each one interface with more than one version. Agents only know the interface.
6. **Log every run.** Each run gets an ID. Every tool call, proposal and decision is recorded with that ID. This is what the admin page shows.
7. **MCP later, only if needed.** Tools are plain Python functions in one registry. An MCP adapter can expose them to outside AI clients later without changing the tools.

## Build order

1. **Agent foundation:** project setup, catalog store, tool registry, model provider, run log.
2. **Shopping assistant:** a customer agent with read only catalog tools, a chat endpoint, and a chat panel in `cartridge-web`.
3. **Restock Crew:** sample sales data, the three agents, store rules, Streamlit page.
4. **Integration:** cost and sales in `cartridge-api`, API store with writes, admin page in `cartridge-web`.

## References

* [Anthropic: Building effective agents](https://www.anthropic.com/engineering/building-effective-agents)
* [OWASP LLM06: Excessive Agency](https://genai.owasp.org/llmrisk/llm06/)
* [GitHub: How to build secure and scalable remote MCP servers](https://github.blog/ai-and-ml/generative-ai/how-to-build-secure-and-scalable-remote-mcp-servers/)
* [Red Hat: MCP security, authentication and authorization](https://www.redhat.com/en/blog/mcp-security-implementing-robust-authentication-and-authorization)
