"""Serve the optional offline semantic demo on the local machine only."""

import argparse
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from semantic import DEFAULT_MODEL, Embedder, present, split_lines


ROOT = Path(__file__).resolve().parent
STATIC = {"/": ("index.html", "text/html; charset=utf-8"),
          "/index.html": ("index.html", "text/html; charset=utf-8"),
          "/match.mjs": ("match.mjs", "text/javascript; charset=utf-8"),
          "/view-model.mjs": ("view-model.mjs", "text/javascript; charset=utf-8"),
          "/app.mjs": ("app.mjs", "text/javascript; charset=utf-8"),
          "/app.css": ("app.css", "text/css; charset=utf-8")}
THRESHOLD = 0.2869322896003723  # Screened MiniLM cutoff selected on calibration cases.
MAX_PAYLOAD = 150_000


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass  # Never put request paths, input text or prediction results into logs.

    def reply(self, status, body, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def json(self, status, result):
        self.reply(status, json.dumps(result).encode(), "application/json; charset=utf-8")

    def local_host(self):
        return self.headers.get("Host") == f"127.0.0.1:{self.server.server_port}"

    def do_GET(self):
        page = STATIC.get(self.path)
        if not self.local_host():
            return self.json(403, {"error": "Open the demo from its 127.0.0.1 address."})
        if page is None:
            return self.json(404, {"error": "Not found."})
        name, mime = page
        self.reply(200, (ROOT / name).read_bytes(), mime)

    def do_POST(self):
        if not self.local_host() or self.headers.get("Origin") != f"http://127.0.0.1:{self.server.server_port}":
            return self.json(403, {"error": "Only the local demo may call this endpoint."})
        if self.path != "/api/semantic":
            return self.json(404, {"error": "Not found."})
        if self.headers.get_content_type() != "application/json":
            return self.json(415, {"error": "Expected JSON."})
        try:
            n = int(self.headers.get("Content-Length", "0"))
            if not 0 < n <= MAX_PAYLOAD:
                raise ValueError
            payload = json.loads(self.rfile.read(n))
            cv, req = payload["cv"], payload["requirements"]
            if not isinstance(cv, str) or not isinstance(req, str) or len(cv) > 20000 or len(req) > 4000:
                raise ValueError
            lines, requirements = split_lines(cv), split_lines(req)
            if not 1 <= len(lines) <= 120 or not 1 <= len(requirements) <= 40:
                raise ValueError
        except (KeyError, TypeError, ValueError):
            return self.json(400, {"error": "Use 1–120 CV lines and 1–40 requirement lines within the field limits."})
        if self.server.embedder is None:
            return self.json(503, {"error": "Start the optional offline server to use semantic comparison."})
        if not self.server.inference.acquire(blocking=False):
            return self.json(503, {"error": "Another local comparison is running. Try again when it finishes."})
        try:
            ranked = self.server.embedder.rank_screened(lines, requirements)
            result = present(lines, requirements, ranked, THRESHOLD)
        except Exception:
            return self.json(500, {"error": "The local model could not finish this comparison."})
        finally:
            self.server.inference.release()
        return self.json(200, {"rows": result})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=3851)
    parser.add_argument("--model-dir", default=DEFAULT_MODEL, type=Path)
    parser.add_argument("--keyword-only", action="store_true", help="serve the UI and keyword baseline without model dependencies")
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
        server.embedder = None if args.keyword_only else Embedder(args.model_dir)
        server.inference = threading.Lock()
        print(f"Offline demo: http://127.0.0.1:{server.server_port}/", flush=True)
        server.serve_forever()


if __name__ == "__main__":
    main()
