import json
import os
import threading
import unittest
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from hivehome.status import Checker, check, load
from hivehome.web import ROOT, make_server


class LinksTest(unittest.TestCase):
    def test_links_file(self):
        d = load(os.path.join(ROOT, "links.example.json"))
        names = [x["name"] for x in d["links"]]
        self.assertEqual(len(names), len(set(names)))
        for x in d["links"]:
            self.assertTrue(x.get("url") or x.get("where"), x["name"])
            self.assertTrue(x["about"] and x["icon"], x["name"])

    def test_bad_category_refused(self):
        path = os.path.join(ROOT, "tests", "bad.json")
        with open(path, "w") as f:
            json.dump({"categories": [{"id": "a"}], "links": [{"cat": "b", "name": "x", "url": "http://x"}]}, f)
        self.addCleanup(os.remove, path)
        with self.assertRaises(ValueError):
            load(path)


def serve(handler):
    srv = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


class CheckTest(unittest.TestCase):
    def test_up_down(self):
        class H(BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(401 if self.path == "/login" else 200)
                self.end_headers()

            def log_message(self, *a):
                pass
        srv = serve(H)
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        base = f"http://127.0.0.1:{srv.server_port}"
        self.assertTrue(check(base + "/")["up"])
        self.assertTrue(check(base + "/login")["up"])   # a login refusal still means the page is there
        self.assertFalse(check("http://127.0.0.1:1/", timeout=1)["up"])


class ServerTest(unittest.TestCase):
    def setUp(self):
        self.data = load(os.path.join(ROOT, "links.example.json"))
        self.checker = Checker(self.data["links"], checker=lambda u: {"up": "192.168.1.16" in u, "ms": 3})
        self.checker.run_once()
        srv = make_server("127.0.0.1", 0, self.data, self.checker)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        self.url = f"http://127.0.0.1:{srv.server_port}"

    def get(self, path):
        try:
            with urllib.request.urlopen(self.url + path) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            return e.code, b""

    def test_pages(self):
        for p in ("/", "/app.js", "/app.css", "/favicon.svg", "/healthz"):
            self.assertEqual(self.get(p)[0], 200, p)
        self.assertEqual(self.get("/../links.json")[0], 404)
        self.assertEqual(self.get("/links.json")[0], 404)

    def test_api(self):
        d = json.loads(self.get("/api/links")[1])
        by_name = {x["name"]: d["status"].get(str(x["id"])) for x in d["links"]}
        self.assertTrue(by_name["Cheap flights"]["up"])
        self.assertFalse(by_name["Home Assistant"]["up"])
        self.assertIsNone(by_name["Frost alert"])
        self.assertIsNone(by_name["AI Coach"])   # check: false


if __name__ == "__main__":
    unittest.main()
