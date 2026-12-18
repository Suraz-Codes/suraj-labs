#!/usr/bin/env python3
"""
cf_source_connect.py - connect the GitHub repo to the Pages project.

Uses POST /accounts/{account_id}/pages/projects/{project_name}/source
(the dedicated "Connect a Git repository" endpoint). PATCH cannot add a
source to an existing Direct Upload project (CF error 8000069).
"""
import json
import os
import sys
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
HERMES = os.environ.get("HERMES_HOME", r"C:\Users\L O Q\AppData\Local\hermes")
API = "https://api.cloudflare.com/client/v4"
AID = "fc2ca9a6713e08bf6fc3356703a0e6d1"
PROJECT = "suraj-labs"


def load(path):
    with open(path, encoding="utf-8") as f:
        return f.read().strip()


def cf_token():
    return load(os.path.join(HERMES, ".env")).split("CLOUDFLARE_PAGES_TOKEN=")[1].split("\n")[0].strip()


def gh_token():
    return load(os.path.join(HERE, ".gh_token"))


def api(base, path, token, method="GET", body=None):
    h = {"Authorization": "Bearer " + token, "Content-Type": "application/json",
         "Accept": "application/vnd.github+json", "User-Agent": "hermes"}
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(base + path, data=data, method=method, headers=h)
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
    cf = cf_token()
    gh = gh_token()

    # repo id + owner id from GitHub
    code, lst = api("https://api.github.com",
                    "/user/repos?per_page=100&affiliation=owner,collaborator", gh)
    repo = None
    owner_id = None
    if code == 200 and isinstance(lst, list):
        for r in lst:
            if (r.get("name") or "").lower() == "suraj-labs":
                repo = r
                owner_id = str((r.get("owner") or {}).get("id", ""))
                break
    if not repo:
        print("REPO_NOT_FOUND")
        return 1
    repo_id = str(repo.get("id"))
    owner = repo.get("owner", {}).get("login")
    print("repo: %s id=%s owner_id=%s" % (repo.get("full_name"), repo_id, owner_id))

    source = {
        "type": "github",
        "config": {
            "owner": owner,
            "owner_id": owner_id,
            "repo_name": repo.get("name"),
            "repo_id": repo_id,
            "production_branch": "main",
            "deployments_enabled": True,
            "production_deployments_enabled": True,
            "preview_deployment_setting": "all",
            "preview_branch_includes": ["*"],
            "preview_branch_excludes": [],
            "path_includes": ["*"],
            "path_excludes": [],
            "pr_comments_enabled": False,
        },
    }

    print("\nPOST .../projects/%s/source" % PROJECT)
    code, res = api(API, "/accounts/%s/pages/projects/%s/source" % (AID, PROJECT),
                    cf, method="POST", body=source)
    print("  HTTP %s" % code)
    if code not in (200, 201):
        errs = json.dumps(res.get("errors"))
        print("  error: %s" % errs[:400])
        if "8000011" in errs or "installation" in errs.lower():
            print()
            print("The Cloudflare Pages GitHub App is not installed on this account/repo.")
            print("One manual step is required:")
            print()
            print("  https://dash.cloudflare.com/?to=/:account/pages/view-project/suraj-labs")
            print()
            print("  Settings -> Builds & deployments -> Connect to Git -> GitHub")
            print("  Install the app on Suraj-Codes/suraj-labs, then run this again.")
        return 1

    r = res.get("result") or {}
    print("  source: %s" % json.dumps(r.get("source"))[:350])
    print("  build : %s" % json.dumps(r.get("build_config"))[:220])
    print("  url   : %s" % r.get("canonical_deployment", {}).get("url"))

    with open(os.path.join(HERE, ".cf_source"), "w", encoding="utf-8") as f:
        f.write(json.dumps(source, indent=1))
    print("\nsaved to .cf_source")
    return 0


if __name__ == "__main__":
    sys.exit(main())
