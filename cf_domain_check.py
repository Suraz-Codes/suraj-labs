#!/usr/bin/env python3
"""cf_domain_check.py - inspect Pages custom-domain validation status."""
import json
import os
import sys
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


def api(path, method="GET", body=None):
    h = {"Authorization": "Bearer " + TOKEN, "Content-Type": "application/json"}
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(API + path, data=data, method=method, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        try:
            return json.loads(e.read().decode())
        except Exception:
            return {"success": False, "errors": [{"code": e.code, "message": str(e)[:200]}]}
    except Exception as e:
        return {"success": False, "errors": [{"message": str(e)[:200]}]}


r = api("/accounts/%s/pages/projects/%s/domains?per_page=50" % (AID, PROJECT))
print("domains endpoint success:", r.get("success"))
for d in (r.get("result") or []):
    print()
    print("  name       :", d.get("name"))
    print("  status     :", d.get("status"))
    print("  validation :", d.get("validation_data"))
    print("  verification:", d.get("verification_data"))

print("\n--- project domains list ---")
p = api("/accounts/%s/pages/projects/%s" % (AID, PROJECT))
res = p.get("result") or {}
doms = res.get("domains")
if isinstance(doms, dict):
    for k, v in doms.items():
        print("  %s -> %s" % (k, json.dumps(v)[:300]))
elif isinstance(doms, list):
    for d in doms:
        print("  ", json.dumps(d)[:300])
else:
    print("  ", repr(doms)[:200])
