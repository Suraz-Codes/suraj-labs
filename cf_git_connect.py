#!/usr/bin/env python3
"""
cf_git_connect.py - connect the GitHub repo to the Cloudflare Pages project.

Cloudflare's Pages git integration needs a GitHub App installation. The API
path is: create a Pages project with source.type=github, then Cloudflare
issues an install URL the owner must open once.

Prints the install URL for the user.
"""
import json
import os
import sys
import urllib.error
import urllib.request

HERMES = os.environ.get("HERMES_HOME", r"C:\Users\L O Q\AppData\Local\hermes")
API = "https://api.cloudflare.com/client/v4"
AID = "fc2ca9a6713e08bf6fc3356703a0e6d1"
PROJECT = "suraj-labs"
OWNER = "Suraj-Codes"
REPO = "suraj-labs"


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
        with urllib.request.urlopen(req, timeout=90) as r:
            return r.status, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode())
        except Exception:
            return e.code, {"message": str(e)[:300]}
    except Exception as e:
        return 0, {"message": str(e)[:300]}


def main():
    print("current project source:")
    code, p = api("/accounts/%s/pages/projects/%s" % (AID, PROJECT))
    if code == 200:
        src = (p.get("result") or {}).get("source")
        print("  %s" % json.dumps(src)[:400])
    print()

    # Try attaching the git source directly. Cloudflare creates the project with
    # source.type=github + repo owner/name; it then returns an install URL.
    body = {
        "name": PROJECT,
        "production_branch": "main",
        "build_config": {
            "build_command": "python3 build.py",
            "destination_dir": "dist",
            "root_dir": "",
        },
        "source": {
            "type": "github",
            "owner": OWNER,
            "repo": REPO,
            "production_branch": "main",
            "pr_comments_enabled": False,
            "deployments_enabled": True,
        },
    }
    code, res = api("/accounts/%s/pages/projects" % AID, method="POST", body=body)
    print("create-with-github-source -> HTTP %s" % code)
    if code in (200, 201):
        r = res.get("result") or {}
        print("  project: %s" % r.get("name"))
        src = r.get("source") or {}
        print("  source : %s" % json.dumps(src)[:400])
        print("  url    : %s" % r.get("canonical_deployment", {}).get("url"))
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                               ".cf_source"), "w", encoding="utf-8") as f:
            f.write(json.dumps(src))
        return 0

    print("  error: %s" % json.dumps(res.get("errors"))[:500])
    print()
    print("Cloudflare needs the GitHub App installed on the repo first.")
    print("Open this page and install it for Suraj-Codes:")
    print()
    print("  https://dash.cloudflare.com/?to=/:account/pages/view-project/suraj-labs")
    print()
    print("Settings -> Builds & deployments -> Connect to Git -> GitHub")
    print("Select the repository Suraj-Codes/suraj-labs and authorise.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
