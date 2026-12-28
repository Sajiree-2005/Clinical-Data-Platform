import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from .query import QueryEngine, RESEARCH

PAGE = Path(__file__).resolve().parent.parent / "web" / "index.html"

def make_handler(out, demo=False):
    engine = QueryEngine(Path(out) / "clinical.db")
    report = json.loads((Path(out) / "report.json").read_text())

    class Handler(BaseHTTPRequestHandler):
        def send(self, status, body, kind="application/json"):
            data = body if isinstance(body, bytes) else json.dumps(body).encode()
            self.send_response(status)
            for key, value in {"Content-Type": kind, "Content-Length": str(len(data)), "Cache-Control": "no-store",
                "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer",
                "Content-Security-Policy": "default-src 'self'; script-src 'self' 'unsafe-inline'; frame-ancestors 'none'; "
                "style-src 'unsafe-inline' https://fonts.googleapis.com; font-src https://fonts.gstatic.com"}.items():
                self.send_header(key, value)
            self.end_headers(); self.wfile.write(data)

        def do_GET(self):
            path = self.path.split("?")[0]
            if path == "/": self.send(200, PAGE.read_bytes(), "text/html; charset=utf-8")
            elif path == "/api/meta":
                self.send(200, {"options": engine.options(), "report": report, "research": RESEARCH, "demo": demo})
            else: self.send(404, {"error": "Not found"})

        def do_POST(self):
            if self.path != "/api/count": return self.send(404, {"error": "Not found"})
            try:
                size = int(self.headers.get("Content-Length", 0))
                if not 0 < size <= 4096: raise ValueError("Request too large or empty")
                self.send(200, engine.count(json.loads(self.rfile.read(size))["filters"]))
            except (ValueError, KeyError, TypeError, OverflowError, RecursionError):
                self.send(400, {"error": "Invalid query"})
    return Handler

def serve(out, host, port, demo=False):
    print(f"Open http://localhost:{port}")
    ThreadingHTTPServer((host, port), make_handler(out, demo)).serve_forever()
