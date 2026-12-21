# Cartridge Agents

AI agents for the Cartridge video game store. A shopping assistant helps customers find games, and the Restock Crew runs the back office. Both read the store through `cartridge-api`, and each agent only gets the tools its role allows.

See [docs/architecture.md](docs/architecture.md) for how it fits together.

## Status

* Done: project setup, catalog store (local file and `cartridge-api` versions)
* Next: tool registry, model provider, run log, then the shopping assistant

## Setup

Requires Python 3.11 or newer.

```bash
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
pytest
```

## Data

`data/catalog.json` is a copy of the products in `cartridge-api/database/create_database_videogamestore.sql`, in the same shape `GET /products` returns. Product IDs match the database.
