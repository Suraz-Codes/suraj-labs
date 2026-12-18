#!/usr/bin/env python3
"""cf_domain_debug.py - raw output for Pages domain endpoints."""
import json
import os
import urllib.error
import urllib.request

HERMES = os.environ.get("HERMES_HOME", r"C:\Users\L O Q\AppData\Local\hermes")
API = "https://api.cloudflare.com/client/v4"
AID = "fc2ca9a6713e08bf6fc3356703a0e6d1"
PROJECT = "suraj-labs"


def load_token():
    with open(os.path.join(HERMES, ".env"), encoding="utf-8") as f:
        for line in f:
            if line.startswith("CLOUDFLARE_PAGES_TOKEN="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    return None


TOKEN = load_token()


def raw(path, method="GET", body=None):
    h = {"Authorization": "Bearer " + TOKEN, "Content-Type": "application/json"}
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(API + path, data=data, method=method, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode())
        except Exception:
            return e.code, {"raw": str(e)}
    except Exception as e:
        return 0, {"err": str(e)[:200]}


for label, path, method, body in [
    ("project GET", "/accounts/%s/pages/projects/%s" % (AID, PROJECT), "GET", None),
    ("domains list", "/accounts/%s/pages/projects/%s/domains" % (AID, PROJECT), "GET", None),
    ("domains list paged", "/accounts/%s/pages/projects/%s/domains?per_page=50" % (AID, PROJECT), "GET", None),
]:
    code, r = raw(path, method, body)
    print("=" * 70)
    print("%s -> HTTP %s" % (label, code))
    print("=" * 70)
    if label == "project GET":
        res = r.get("result") or {}
        for k in ("name", "subdomain", "canonical_deployment", "latest_deployment",
                  "domains", "production_branch", "build_config", "source"):
            if k in res:
                print("  %-22s %s" % (k, json.dumps(res[k])[:400]))
    else:
        print(json.dumps(r)[:1500])
    print()
