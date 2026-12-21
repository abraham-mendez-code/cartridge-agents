"""Agent service. POST /chat answers a customer with the shopping assistant.

Run it with: python -m cartridge_agents.server
"""

import json
import logging
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from cartridge_agents.assistant import reply
from cartridge_agents.catalog import ApiCatalogStore, FileCatalogStore

PORT = int(os.environ.get("PORT", "8000"))
# ponytail: any origin by default, same as cartridge-api. Set CARTRIDGE_WEB_ORIGIN before going live.
WEB_ORIGIN = os.environ.get("CARTRIDGE_WEB_ORIGIN", "*")
MAX_MESSAGES = 20
MAX_LENGTH = 2000
MAX_BODY = 64_000

api_url = os.environ.get("CARTRIDGE_API_URL")
store = ApiCatalogStore(api_url) if api_url else FileCatalogStore()


def parse_conversation(body: bytes) -> list[dict]:
    """Only user and assistant text from the browser. Raises ValueError on anything else."""
    try:
        data = json.loads(body)
    except json.JSONDecodeError:
        raise ValueError("body must be JSON")
    messages = data.get("messages") if isinstance(data, dict) else None
    if not isinstance(messages, list) or not 0 < len(messages) <= MAX_MESSAGES:
        raise ValueError(f"messages must be a list of 1 to {MAX_MESSAGES} messages")
    for m in messages:
        if (not isinstance(m, dict) or m.get("role") not in ("user", "assistant")
                or not isinstance(m.get("content"), str) or len(m["content"]) > MAX_LENGTH):
            raise ValueError(f"each message needs a role of user or assistant and text up to {MAX_LENGTH} characters")
    if messages[-1]["role"] != "user":
        raise ValueError("the last message must be from the user")
    return [{"role": m["role"], "content": m["content"]} for m in messages]


class Handler(BaseHTTPRequestHandler):
    def _send(self, status, data=None):
        body = json.dumps(data).encode() if data is not None else b""
        self.send_response(status)
        self.send_header("Access-Control-Allow-Origin", WEB_ORIGIN)
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self._send(204)

    def do_POST(self):
        if self.path != "/chat":
            return self._send(404, {"message": "Not found"})
        length = int(self.headers.get("Content-Length") or 0)
        if length > MAX_BODY:
            return self._send(413, {"message": "Message is too long."})
        try:
            conversation = parse_conversation(self.rfile.read(length))
        except ValueError as e:
            return self._send(400, {"message": str(e)})
        try:
            return self._send(200, {"reply": reply(store, conversation)})
        except Exception:
            logging.exception("chat failed")  # details stay in the server log, never sent to the browser
            return self._send(502, {"message": "The assistant is unavailable right now. Please try again."})


if __name__ == "__main__":
    print(f"Agent service on http://localhost:{PORT}/chat")
    ThreadingHTTPServer(("", PORT), Handler).serve_forever()
