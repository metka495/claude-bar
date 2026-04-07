from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from typing import Any, Callable
from urllib.parse import urlparse, parse_qs


class HookRequestHandler(BaseHTTPRequestHandler):
    server: "HookServer"

    def do_POST(self) -> None:
        if self.path != "/events":
            self.send_error(404)
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
            body = self.rfile.read(length)
            payload = json.loads(body.decode("utf-8"))
            self.server.dispatch_payload(payload)
        except Exception as exc:
            self.send_response(400)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"ok": False, "error": str(exc)}).encode("utf-8"))
            return

        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(b'{"ok":true}')

    def do_GET(self) -> None:
        try:
            parsed = urlparse(self.path)

            if parsed.path == "/choice":
                params = parse_qs(parsed.query)
                event_id = params.get("event_id", [""])[0]
                if not event_id:
                    self._json_response(400, {"ok": False, "error": "missing event_id"})
                    return
                choice = self.server.get_choice(event_id)
                if choice is None:
                    self._json_response(200, {"ok": True, "choice": None, "answered": False})
                else:
                    self._json_response(200, {"ok": True, "choice": choice, "answered": True})
                return

            self.send_error(404)
        except Exception as exc:
            self._json_response(500, {"ok": False, "error": str(exc)})

    def _json_response(self, code: int, data: dict) -> None:
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(data, ensure_ascii=False).encode("utf-8"))

    def log_message(self, format: str, *args: Any) -> None:
        return


class HookServer(ThreadingHTTPServer):
    def __init__(
        self,
        host: str,
        port: int,
        dispatch: Callable[[dict[str, Any]], None],
        get_choice: Callable[[str], str | None],
    ) -> None:
        super().__init__((host, port), HookRequestHandler)
        self._dispatch = dispatch
        self._get_choice = get_choice

    def dispatch_payload(self, payload: dict[str, Any]) -> None:
        self._dispatch(payload)

    def get_choice(self, event_id: str) -> str | None:
        return self._get_choice(event_id)


class HookServerController:
    def __init__(
        self,
        host: str,
        port: int,
        dispatch: Callable[[dict[str, Any]], None],
        get_choice: Callable[[str], str | None],
    ) -> None:
        self._server = HookServer(host, port, dispatch, get_choice)
        self._thread = Thread(target=self._server.serve_forever, daemon=True)

    def start(self) -> None:
        self._thread.start()

    def stop(self) -> None:
        self._server.shutdown()
        self._server.server_close()
        self._thread.join(timeout=1)
