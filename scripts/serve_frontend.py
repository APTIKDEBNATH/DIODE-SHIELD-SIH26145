"""
serve_frontend.py
Serves frontend/ over localhost with strict no-cache headers so UI edits
always take effect immediately without stale browser ETag/304 hits.
"""

from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
import sys


class NoCacheHandler(SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0")
        self.send_header("Pragma", "no-cache")
        self.send_header("Expires", "0")
        super().end_headers()


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8088
    directory = os.path.join(os.getcwd(), "frontend")
    handler = partial(NoCacheHandler, directory=directory)
    server = ThreadingHTTPServer(("127.0.0.1", port), handler)
    print(f"Serving DIODE-SHIELD (no-cache) on http://localhost:{port}")
    server.serve_forever()


if __name__ == "__main__":
    main()
