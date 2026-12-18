#!/usr/bin/env python3
"""gh_repo_probe.py - diagnose repo lookup for the GitHub account."""
import json
import os
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
TOKEN = open(os.path.join(HERE, ".gh_token"), encoding="utf-8").read().strip()
H = {"Authorization": "Bearer " + TOKEN, "Accept": "application/vnd.github+json",
     "User-Agent": "hermes"}


def get(path):
    req = urllib.request.Request("https://api.github.com" + path, headers=H)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode())
        except Exception:
            return e.code, {"message": str(e)[:200]}
    except Exception as e:
        return 0, {"message": str(e)[:200]}


code, d = get("/user")
print("GET /user -> %s" % code)
print("  login : %s" % d.get("login"))
print("  type  : %s" % d.get("type"))
print("  name  : %s" % d.get("name"))
print("  perms : %s" % json.dumps(d.get("permissions")))

code, d = get("/user/repos")
print("\nGET /user/repos -> %s" % code)
if isinstance(d, list):
    print("  count: %d" % len(d))
    for r in d:
        print("   - %s | id=%s | private=%s" % (r.get("full_name"), r.get("id"), r.get("private")))
else:
    print("  %s" % json.dumps(d)[:250])

code, d = get("/repos/Suraj-Codes/suraj-labs")
print("\nGET /repos/Suraj-Codes/suraj-labs -> %s" % code)
if code == 200:
    print("  id       : %s" % d.get("id"))
    print("  full_name: %s" % d.get("full_name"))
    print("  private  : %s" % d.get("private"))
    print("  size     : %s KB" % d.get("size"))
else:
    print("  %s" % json.dumps(d)[:200])
