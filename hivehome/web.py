"""Web server: the page and /api/links (links plus the latest up/down results)."""
import json
import logging
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATIC = os.path.join(ROOT, "static")
FILES = {"/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"),
         "/app.css": ("app.css", "text/css"), "/favicon.svg": ("favicon.svg", "image/svg+xml")}
log = logging.getLogger("hivehome")


def make_server(host, port, data, checker):
    class Handler(BaseHTTPRequestHandler):
        server_version, sys_version = "hive-home", ""
        timeout = 20

        def log_message(self, fmt, *args):
            log.debug(fmt, *args)

        def send(self, code, body, ctype="application/json"):
            body = body if isinstance(body, bytes) else body.encode()
            self.send_response(code)
            for k, v in (("Content-Type", ctype + "; charset=utf-8"), ("Content-Length", len(body)),
                         ("Cache-Control", "no-cache"), ("X-Content-Type-Options", "nosniff"),
                         ("X-Frame-Options", "DENY"), ("Referrer-Policy", "no-referrer"),
                         ("Content-Security-Policy", "default-src 'self'; img-src 'self' data:")):
                self.send_header(k, str(v))
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)

        def do_HEAD(self):
            self.do_GET()

        def do_GET(self):
            path = self.path.split("?", 1)[0]
            try:
                if path in FILES:
                    name, ctype = FILES[path]
                    with open(os.path.join(STATIC, name), "rb") as f:
                        return self.send(200, f.read(), ctype)
                if path == "/api/links":
                    return self.send(200, json.dumps({**data, "status": checker.result, "checked_at": checker.at}))
                if path == "/healthz":
                    return self.send(200, json.dumps({"ok": True}))
                self.send(404, json.dumps({"error": "not found"}))
            except (BrokenPipeError, ConnectionResetError):
                pass

    class Server(ThreadingHTTPServer):
        daemon_threads = True

    return Server((host, port), Handler)
