# Cartridge Agents

AI agents for the Cartridge video game store. A shopping assistant helps customers find games, and the Restock Crew runs the back office. Both read the store through `cartridge-api`, and each agent only gets the tools its role allows.

See [docs/architecture.md](docs/architecture.md) for how it fits together.

## Status

* Done: project setup, catalog store, customer tool set, shopping assistant, `POST /chat` endpoint
* Next: chat panel in `cartridge-web`

## Setup

Requires Python 3.11 or newer.

```bash
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
pytest
```

## Run the shopping assistant

1. Install [Ollama](https://ollama.com) and pull a model that supports tool calling:

   ```bash
   ollama pull qwen3:8b
   ```

2. Start the agent service:

   ```bash
   python -m cartridge_agents.server
   ```

3. Ask it something:

   ```bash
   curl -X POST http://localhost:8000/chat -H "Content-Type: application/json" \
     -d '{"messages": [{"role": "user", "content": "Any RPGs under $40?"}]}'
   ```

Settings (environment variables):

| Name | Default | What it does |
|---|---|---|
| `CARTRIDGE_MODEL` | `qwen3:8b` | Ollama model to use |
| `OLLAMA_URL` | `http://localhost:11434` | Where Ollama is running |
| `CARTRIDGE_API_URL` | not set | Read the catalog from `cartridge-api` (for example `http://localhost:8080`) instead of `data/catalog.json` |
| `CARTRIDGE_WEB_ORIGIN` | `*` | Browser origin allowed to call the service. Set it to the `cartridge-web` address before going live |
| `PORT` | `8000` | Port for the agent service |

## Data

`data/catalog.json` is a copy of the products in `cartridge-api/database/create_database_videogamestore.sql`, in the same shape `GET /products` returns. Product IDs match the database.
