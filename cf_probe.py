#!/usr/bin/env python3
"""cf_probe.py - determine exactly what the Cloudflare token can reach."""
import json
import os
import sys
import urllib.error
import urllib.request

HERMES = os.environ.get("HERMES_HOME", r"C:\Users\L O Q\AppData\Local\hermes")
API = "https://api.cloudflare.com/client/v4"


def load_token():
    with open(os.path.join(HERMES, ".env"), encoding="utf-8") as f:
        for line in f:
            if line.startswith("CLOUDFLARE_API_TOKEN="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    return None


def api(path, token, method="GET", body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(API + path, data=data, method=method, headers={
        "Authorization": "Bearer " + token, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        try:
            return json.loads(e.read().decode())
        except Exception:
            return {"success": False, "errors": [{"code": e.code, "message": str(e)[:150]}]}
    except Exception as e:
        return {"success": False, "errors": [{"message": str(e)[:120]}]}


def show(label, r, extract=None):
    ok = r.get("success")
    if ok:
        val = extract(r) if extract else "%d result(s)" % len(r.get("result") or [])
    else:
        errs = r.get("errors") or []
        val = "; ".join(str(e.get("message", e))[:80] for e in errs[:2]) or "error"
    print("  %-42s %-6s %s" % (label, "OK" if ok else "FAIL", val))


def main():
    tok = load_token()
    print("Cloudflare token probe")
    print("=" * 74)

    z = api("/zones?per_page=50", tok)
    zones = z.get("result") or []
    print("\n[zones]")
    show("GET /zones", z, lambda r: "%d: %s" % (
        len(r["result"]), [x.get("name") for x in r["result"]]))
    for zz in zones:
        print("      id=%s name=%s status=%s" % (
            zz.get("id"), zz.get("name"), zz.get("status")))
        zid = zz.get("id")
        show("  GET /zones/{id}/dns_records", api("/zones/%s/dns_records?per_page=5" % zid, tok),
             lambda r: "%d record(s)" % len(r.get("result") or []))
        show("  GET /zones/{id}/pages/projects", api("/zones/%s/pages/projects" % zid, tok),
             lambda r: "%d: %s" % (len(r.get("result") or []),
                                   [p.get("name") for p in r.get("result") or []]))
        show("  GET /zones/{id}/rulesets", api("/zones/%s/rulesets" % zid, tok),
             lambda r: "%d ruleset(s)" % len(r.get("result") or []))

    print("\n[user]")
    show("GET /user/tokens/verify", api("/user/tokens/verify", tok),
         lambda r: r["result"].get("status"))
    show("GET /user/tokens", api("/user/tokens", tok),
         lambda r: "%d token(s)" % len(r.get("result") or []))
    show("GET /accounts", api("/accounts", tok),
         lambda r: "%d: %s" % (len(r.get("result") or []),
                               [a.get("name") for a in r.get("result") or []]))

    print("\n[accounts guessed from zone list]")
    for zz in zones:
        aid = zz.get("account", {}).get("id")
        if not aid:
            continue
        print("  account %s (%s)" % (aid, zz.get("account", {}).get("name")))
        show("    GET /accounts/{id}/pages/projects",
             api("/accounts/%s/pages/projects" % aid, tok),
             lambda r: "%d: %s" % (len(r.get("result") or []),
                                   [p.get("name") for p in r.get("result") or []]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
