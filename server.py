"""Render-ready web server with built-in auto-ping keep-alive for DIODE SHIELD."""

from __future__ import annotations

from datetime import datetime, timezone
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
import threading
import time
import urllib.error
import urllib.request


START_TIME = time.time()


class DiodeServerHandler(SimpleHTTPRequestHandler):
    """Serves the frontend directory and health/keep-alive endpoints."""

    def end_headers(self) -> None:
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0")
        self.send_header("Pragma", "no-cache")
        self.send_header("Expires", "0")
        super().end_headers()

    def do_GET(self) -> None:
        clean_path = self.path.split("?", 1)[0]
        if clean_path in ("/health", "/ping"):
            payload = {
                "status": "ok",
                "service": "diode-shield-sih26145",
                "tx_bytes": 0,
                "uptime_sec": round(time.time() - START_TIME, 2),
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
            body = json.dumps(payload).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        super().do_GET()

    def do_HEAD(self) -> None:
        clean_path = self.path.split("?", 1)[0]
        if clean_path in ("/health", "/ping"):
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            return
        super().do_HEAD()


def _keepalive_loop(target_url: str, interval_sec: int) -> None:
    """Periodically pings the public health endpoint to prevent free-tier spin-down."""
    print(f"[keep-alive] Auto-ping enabled -> {target_url} every {interval_sec}s", flush=True)
    # Short initial delay so the HTTP server is bound before the first ping
    time.sleep(10)
    while True:
        try:
            req = urllib.request.Request(
                target_url,
                headers={"User-Agent": "DIODE-SHIELD-KeepAlive/1.0"},
                method="GET",
            )
            with urllib.request.urlopen(req, timeout=15) as resp:
                print(
                    f"[keep-alive] Ping {target_url} -> HTTP {resp.status} at "
                    f"{datetime.now(timezone.utc).isoformat()}",
                    flush=True,
                )
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            print(f"[keep-alive] Ping warning for {target_url}: {exc}", flush=True)
        time.sleep(interval_sec)


def start_keepalive(port: int) -> None:
    """Starts the background auto-ping thread if enabled."""
    if os.environ.get("DISABLE_KEEPALIVE", "0") == "1":
        print("[keep-alive] Disabled via DISABLE_KEEPALIVE=1", flush=True)
        return

    external_url = os.environ.get("KEEPALIVE_URL") or os.environ.get("RENDER_EXTERNAL_URL")
    if external_url:
        base = external_url.rstrip("/")
        target_url = base if base.endswith(("/health", "/ping")) else f"{base}/health"
    else:
        target_url = f"http://127.0.0.1:{port}/health"

    try:
        interval_sec = max(60, int(os.environ.get("KEEPALIVE_INTERVAL_SEC", "600")))
    except ValueError:
        interval_sec = 600

    worker = threading.Thread(
        target=_keepalive_loop,
        args=(target_url, interval_sec),
        name="keepalive-pinger",
        daemon=True,
    )
    worker.start()


def main() -> None:
    port = int(os.environ.get("PORT", "8088"))
    base_dir = os.path.dirname(os.path.abspath(__file__))
    frontend_dir = os.path.join(base_dir, "frontend")

    handler = partial(DiodeServerHandler, directory=frontend_dir)
    server = ThreadingHTTPServer(("0.0.0.0", port), handler)
    print(f"Serving DIODE SHIELD on http://0.0.0.0:{port} (dir={frontend_dir})", flush=True)
    start_keepalive(port)
    server.serve_forever()


if __name__ == "__main__":
    main()
