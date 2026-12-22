"""Checks every link's address in the background. Only addresses from links.json are ever fetched."""
import concurrent.futures
import json
import ssl
import threading
import time
import urllib.error
import urllib.request

TLS = ssl._create_unverified_context()   # home devices use self-signed certificates


def load(path):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    cats = {c["id"] for c in data["categories"]}
    for i, x in enumerate(data["links"]):
        if x["cat"] not in cats:
            raise ValueError(f"link {x['name']!r}: unknown category {x['cat']!r}")
        for k in ("url", "check", "away"):
            if isinstance(x.get(k), str) and not x[k].startswith(("http://", "https://")):
                raise ValueError(f"link {x['name']!r}: {k} must start with http:// or https://")
        x["id"] = i
    return data


def check(url, timeout=5):
    """Any HTTP answer, even a login refusal, means the page is up."""
    start = time.monotonic()
    req = urllib.request.Request(url, headers={"User-Agent": "hive-home status check"})
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=TLS) as r:
            r.read(1)
    except urllib.error.HTTPError:
        pass
    except Exception:
        return {"up": False, "ms": None}
    return {"up": True, "ms": round((time.monotonic() - start) * 1000)}


class Checker(threading.Thread):
    def __init__(self, links, every=60, checker=check):
        super().__init__(daemon=True, name="status")
        self.targets = {x["id"]: x.get("check") or x["url"] for x in links
                        if x.get("url") and x.get("check") is not False}   # false: the hive can't reach it
        self.every, self.checker = every, checker
        self.result, self.at = {}, None

    def run_once(self):
        with concurrent.futures.ThreadPoolExecutor(8) as ex:
            found = dict(zip(self.targets, ex.map(self.checker, self.targets.values())))
        self.result, self.at = found, time.time()

    def run(self):
        while True:
            self.run_once()
            time.sleep(self.every)
