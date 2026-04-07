from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from typing import Any, Callable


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

    def log_message(self, format: str, *args: Any) -> None:
        return


class HookServer(ThreadingHTTPServer):
    def __init__(self, host: str, port: int, dispatch: Callable[[dict[str, Any]], None]) -> None:
        super().__init__((host, port), HookRequestHandler)
        self._dispatch = dispatch

    def dispatch_payload(self, payload: dict[str, Any]) -> None:
        self._dispatch(payload)


class HookServerController:
    def __init__(self, host: str, port: int, dispatch: Callable[[dict[str, Any]], None]) -> None:
        self._server = HookServer(host, port, dispatch)
        self._thread = Thread(target=self._server.serve_forever, daemon=True)

    def start(self) -> None:
        self._thread.start()

    def stop(self) -> None:
        self._server.shutdown()
        self._server.server_close()
        self._thread.join(timeout=1)
