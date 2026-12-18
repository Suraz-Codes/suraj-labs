#!/usr/bin/env python3
"""cf_deploy_status.py - inspect a Pages deployment in detail."""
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


def api(path):
    req = urllib.request.Request(API + path, headers={
        "Authorization": "Bearer " + TOKEN, "Content-Type": "application/json"})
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


r = api("/accounts/%s/pages/projects/%s/deployments?per_page=5" % (AID, PROJECT))
if not r.get("success"):
    print("LIST FAILED:", json.dumps(r.get("errors"))[:300])
    sys.exit(1)

deps = r.get("result") or []
print("deployments: %d" % len(deps))
for d in deps[:5]:
    print()
    print("  id      :", d.get("id"))
    print("  url     :", d.get("url"))
    print("  env     :", d.get("environment"))
    print("  stage   :", d.get("latest_stage", {}).get("name"))
    print("  created :", d.get("created_on"))
    stages = d.get("stages") or []
    for s in stages:
        print("     stage %-16s %s" % (s.get("name"), s.get("started_on")))
    # deployment stages endpoint
    st = api("/accounts/%s/pages/projects/%s/deployments/%s" % (AID, PROJECT, d.get("id")))
    res = st.get("result") or {}
    ls = res.get("latest_stage") or {}
    if ls:
        print("  latest_stage:", ls.get("name"), "| ended:", ls.get("ended_on"))
    aliases = res.get("aliases")
    if aliases:
        print("  aliases :", aliases)
