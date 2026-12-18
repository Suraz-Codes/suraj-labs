#!/usr/bin/env python3
"""
cf_dns_switch.py - point the apex and www at the Cloudflare Pages project.

- deletes apex A records (Blogger origin IPs)
- creates apex CNAME -> <project>.pages.dev (proxied)
- updates www CNAME -> <project>.pages.dev (proxied)
- lists redirect rules so they can be reviewed after cutover

Prints every change and verifies by reading the records back.
"""
import json
import os
import sys
import urllib.error
import urllib.request

HERMES = os.environ.get("HERMES_HOME", r"C:\Users\L O Q\AppData\Local\hermes")
API = "https://api.cloudflare.com/client/v4"
PROJECT = "suraj-labs"
DOMAIN = "surajchaudhary.com.np"
ZID = "79632c8a3ff162bce859dc3245f23498"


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


def records():
    r = api("/zones/%s/dns_records?per_page=200" % ZID)
    return r.get("result") or []


def main():
    target = "%s.pages.dev" % PROJECT
    print("target: %s\n" % target)

    recs = records()
    apex = [r for r in recs if r.get("name") == DOMAIN]
    www = [r for r in recs if r.get("name") == "www." + DOMAIN]

    print("BEFORE:")
    for r in recs:
        print("  %-6s %-32s -> %s" % (r.get("type"), r.get("name"), r.get("content")))
    print()

    # 1. apex: delete old A/AAAA records, ensure a CNAME to pages.dev
    for r in apex:
        if r.get("type") in ("A", "AAAA"):
            d = api("/zones/%s/dns_records/%s" % (ZID, r["id"]), method="DELETE")
            print("  deleted apex %s -> %s : %s" % (
                r["type"], r.get("content"), "ok" if d.get("success") else "FAIL"))
    apex_cname = [r for r in apex if r.get("type") == "CNAME"]
    if apex_cname:
        if apex_cname[0].get("content") != target:
            u = api("/zones/%s/dns_records/%s" % (ZID, apex_cname[0]["id"]), method="PUT",
                    body={"type": "CNAME", "name": DOMAIN, "content": target,
                          "ttl": 1, "proxied": True})
            print("  updated apex CNAME -> %s : %s" % (target, "ok" if u.get("success") else "FAIL"))
        else:
            print("  apex CNAME already correct")
    else:
        c = api("/zones/%s/dns_records" % ZID, method="POST",
                body={"type": "CNAME", "name": DOMAIN, "content": target,
                      "ttl": 1, "proxied": True})
        print("  created apex CNAME -> %s : %s" % (target, "ok" if c.get("success") else "FAIL"))

    # 2. www: repoint from ghs.google.com to pages.dev
    if www:
        for r in www:
            if r.get("type") == "CNAME" and r.get("content") != target:
                u = api("/zones/%s/dns_records/%s" % (ZID, r["id"]), method="PUT",
                        body={"type": "CNAME", "name": "www." + DOMAIN, "content": target,
                              "ttl": 1, "proxied": True})
                print("  updated www CNAME %s -> %s : %s" % (
                    r.get("content"), target, "ok" if u.get("success") else "FAIL"))
    else:
        c = api("/zones/%s/dns_records" % ZID, method="POST",
                body={"type": "CNAME", "name": "www." + DOMAIN, "content": target,
                      "ttl": 1, "proxied": True})
        print("  created www CNAME -> %s : %s" % (target, "ok" if c.get("success") else "FAIL"))

    print("\nAFTER (read back from API):")
    ok = True
    for r in records():
        print("  %-6s %-32s -> %s" % (r.get("type"), r.get("name"), r.get("content")))
        if r.get("name") in (DOMAIN, "www." + DOMAIN) and r.get("content") != target:
            ok = False
    print("\nDNS_TARGET_OK" if ok else "\nDNS_MISMATCH - review above")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
