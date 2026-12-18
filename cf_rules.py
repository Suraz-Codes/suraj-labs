#!/usr/bin/env python3
"""
cf_rules.py - list and manage Cloudflare zone redirect rules.

Used to inspect the legacy apex->www redirect rule (created for the Blogger
setup) and optionally remove it once Pages owns the domain.
"""
import json
import os
import sys
import urllib.error
import urllib.request

HERMES = os.environ.get("HERMES_HOME", r"C:\Users\L O Q\AppData\Local\hermes")
API = "https://api.cloudflare.com/client/v4"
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


def list_all():
    """Walk every ruleset phase and print redirect-ish rules."""
    r = api("/zones/%s/rulesets" % ZID)
    if not r.get("success"):
        print("RULESETS_FAILED: %s" % json.dumps(r.get("errors"))[:250])
        return
    for rs in r.get("result") or []:
        phase = rs.get("phase")
        rules = rs.get("rules") or []
        print("ruleset %-14s id=%s (%d rules)" % (phase, rs.get("id"), len(rules)))
        for rule in rules:
            action = rule.get("action") or ""
            if "redirect" not in action.lower() and "route" not in action.lower():
                continue
            print("   rule id=%s  action=%s  enabled=%s" % (
                rule.get("id"), action, rule.get("enabled")))
            print("      expression: %s" % json.dumps(rule.get("expression"))[:200])
            act = rule.get("action_parameters") or {}
            for k, v in act.items():
                if k in ("redirect", "host", "path", "query_string"):
                    print("      %s: %s" % (k, json.dumps(v)[:250]))
            print("      description: %s" % rule.get("description"))
    print()


def delete_rule(rule_id, description=""):
    r = api("/zones/%s/rulesets/%s/rules/%s" % (ZID, REDIRECT_RULESET, rule_id),
            method="DELETE")
    print("delete %s -> %s %s" % (rule_id, "ok" if r.get("success") else "FAIL",
                                   json.dumps(r.get("errors"))[:200] if not r.get("success") else ""))


REDIRECT_RULESET = None


def find_redirect_ruleset():
    r = api("/zones/%s/rulesets" % ZID)
    for rs in r.get("result") or []:
        if rs.get("phase") == "http_request_redirect_settings":
            return rs.get("id")
    return None


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "list"
    if cmd == "list":
        list_all()
    elif cmd == "delete":
        rid = sys.argv[2]
        rsid = find_redirect_ruleset()
        if not rsid:
            print("no redirect ruleset found")
            sys.exit(1)
        REDIRECT_RULESET = rsid
        delete_rule(rid)
    else:
        print("usage: cf_rules.py list|delete <rule_id>")
