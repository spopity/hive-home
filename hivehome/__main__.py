"""The hive's start page: links to every project, with a live up/down check."""
import argparse
import logging
import os

from .status import Checker, load
from .web import ROOT, make_server

log = logging.getLogger("hivehome")
def main():
    ap = argparse.ArgumentParser(prog="hivehome")
    ap.add_argument("--host", default="0.0.0.0")
    ap.add_argument("--port", type=int, default=80)
    own = os.path.join(ROOT, "links.json")   # your own list, not in git; the example until there is one
    ap.add_argument("--links", default=own if os.path.exists(own) else os.path.join(ROOT, "links.example.json"))
    a = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(name)s: %(message)s")
    data = load(a.links)
    checker = Checker(data["links"])
    checker.start()
    server = make_server(a.host, a.port, data, checker)
    log.info("listening on %s:%s with %d links", a.host, a.port, len(data["links"]))
    server.serve_forever()


main()
