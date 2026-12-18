#!/usr/bin/env python3
"""
cf_check.py - verify the Cloudflare API token in Hermes .env and list what it can do.

Read-only. Never prints the token.
"""
import json
import os
import sys
import urllib.error
import urllib.request

HERMES = os.environ.get("HERMES_HOME", r"C:\Users\L O Q\AppData\Local\hermes")
ENV = os.path.join(HERMES, ".env")
API = "https://api.cloudflare.com/client/v4"


def load_token():
    if not os.path.exists(ENV):
        return None
    with open(ENV, encoding="utf-8") as f:
        for line in f:
            if line.startswith("CLOUDFLARE_API_TOKEN="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    return None


def api(path, token, method="GET", body=None):
    url = API + path
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={
        "Authorization": "Bearer " + token,
        "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        try:
            return json.loads(e.read().decode())
        except Exception:
            return {"success": False, "errors": [{"code": e.code, "message": str(e)}]}
    except Exception as e:
        return {"success": False, "errors": [{"message": str(e)[:120]}]}


def main():
    token = load_token()
    if not token:
        print("NO_TOKEN_FOUND in %s" % ENV)
        return 1
    print("token length: %d chars" % len(token))

    v = api("/user/tokens/verify", token)
    res = v.get("result") or {}
    print("verify: success=%s status=%s expires=%s" % (
        v.get("success"), res.get("status"), res.get("expires_on")))

    acc = api("/accounts?per_page=10", token)
    accounts = acc.get("result") or []
    print("\naccounts accessible: %d" % len(accounts))
    for a in accounts:
        print("  - %s  (%s)" % (a.get("name"), a.get("id")))
        aid = a.get("id")

        pages = api("/accounts/%s/pages/projects?per_page=20" % aid, token)
        if pages.get("success"):
            plist = pages.get("result") or []
            print("    Pages projects: %d %s" % (
                len(plist), [p.get("name") for p in plist]))
        else:
            err = (pages.get("errors") or [{}])[0]
            print("    Pages projects: NOT PERMITTED (%s)" % str(err.get("message"))[:90])

        zones = api("/zones?per_page=20&name=surajchaudhary.com.np", token)
        if zones.get("success"):
            for z in (zones.get("result") or []):
                print("    zone: %s  id=%s  status=%s  plan=%s" % (
                    z.get("name"), z.get("id"), z.get("status"),
                    (z.get("plan") or {}).get("name")))
        else:
            err = (zones.get("errors") or [{}])[0]
            print("    zone list: NOT PERMITTED (%s)" % str(err.get("message"))[:90])

    return 0


if __name__ == "__main__":
    sys.exit(main())
