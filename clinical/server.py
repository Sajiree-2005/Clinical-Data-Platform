import json, os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from . import selftest, sessions
from .query import QueryEngine, RESEARCH

WEB = Path(__file__).resolve().parent.parent / "web" / "index.html"

def make_handler(out):
    sample = {"state": "ready", "engine": QueryEngine(Path(out) / "clinical.db"), "check": None,
              "report": json.loads((Path(out) / "report.json").read_text())}
    uploads = not os.environ.get("VERCEL")   # serverless caps request bodies at a few MB

    class Handler(BaseHTTPRequestHandler):
        timeout = 120

        def send(self, status, body, kind="application/json"):
            data = body if isinstance(body, bytes) else json.dumps(body).encode()
            self.send_response(status)
            for key, value in {"Content-Type": kind, "Content-Length": str(len(data)), "Cache-Control": "no-store",
                "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer",
                "Content-Security-Policy": "default-src 'self'; script-src 'self' 'unsafe-inline'; frame-ancestors 'none'; "
                "style-src 'unsafe-inline' https://fonts.googleapis.com; font-src https://fonts.gstatic.com"}.items():
                self.send_header(key, value)
            self.end_headers(); self.wfile.write(data)

        def route(self):
            url = urlsplit(self.path)
            sid = parse_qs(url.query).get("s", ["sample"])[0]
            return url.path, sample if sid == "sample" else sessions.sessions.get(sid)

        def do_GET(self):
            path, session = self.route()
            if path == "/": return self.send(200, WEB.read_bytes(), "text/html; charset=utf-8")
            if not session: return self.send(404, {"error": "This dataset has expired. Upload it again."})
            if path == "/api/status":
                return self.send(200, {"state": session["state"], "stage": session.get("stage")})
            if path == "/api/meta" and session["state"] == "ready":
                return self.send(200, {"options": session["engine"].options(), "report": session["report"],
                                       "check": session["check"], "research": RESEARCH, "uploads": uploads})
            self.send(404, {"error": "Not found"})

        def do_POST(self):
            path, session = self.route()
            try:
                size = int(self.headers.get("Content-Length", 0))
                if path == "/api/upload" and uploads:
                    return self.send(202, {"id": sessions.start(self.rfile, size)})
                if path == "/api/selftest":
                    return self.send(200, {"results": selftest.run()})
                if path == "/api/count" and session and session["state"] == "ready" and 0 < size <= 4096:
                    return self.send(200, session["engine"].count(json.loads(self.rfile.read(size))["filters"]))
                raise ValueError("Invalid request or expired dataset")
            except ValueError as problem:
                self.send(400, {"error": str(problem)[:200]})
            except (KeyError, TypeError, OverflowError, RecursionError):
                self.send(400, {"error": "Invalid query"})
    return Handler

def serve(out, host, port):
    print(f"Open http://localhost:{port}")
    ThreadingHTTPServer((host, port), make_handler(out)).serve_forever()
