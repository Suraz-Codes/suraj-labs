#!/usr/bin/env python3
"""
cf_git_connect2.py - connect the GitHub repo to the existing Pages project.

Uses the documented source.config shape:
  source: { type: "github", config: { owner, repo_name, repo_id, ... } }

Also verifies the repo exists and fetches its numeric id via the GitHub API.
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
OWNER = "Suraj-Codes"
REPO = "suraj-labs"


def load_cf_token():
    with open(os.path.join(HERMES, ".env"), encoding="utf-8") as f:
        for line in f:
            if line.startswith("CLOUDFLARE_PAGES_TOKEN="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    return None


def load_gh_token():
    p = os.path.join(HERE, ".gh_token")
    if not os.path.exists(p):
        return None
    return open(p, encoding="utf-8").read().strip() or None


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
    cf = load_cf_token()
    gh = load_gh_token()
    if not cf or not gh:
        print("missing token (cf=%s gh=%s)" % (bool(cf), bool(gh)))
        return 1

    # get repo id from GitHub. Direct /repos/{owner}/{repo} can 404 for a
    # freshly created repo (propagation delay), so fall back to /user/repos.
    code, info = api("https://api.github.com", "/repos/%s/%s" % (OWNER, REPO), gh)
    repo_id = str(info.get("id")) if code == 200 else None
    if not repo_id:
        code, lst = api("https://api.github.com",
                        "/user/repos?per_page=100&affiliation=owner,collaborator", gh)
        if code == 200 and isinstance(lst, list):
            for r in lst:
                if (r.get("name") or "").lower() == REPO.lower():
                    repo_id = str(r.get("id"))
                    info = r
                    break
    if not repo_id:
        print("GH_REPO_LOOKUP_FAILED: repo %s/%s not found" % (OWNER, REPO))
        return 1
    print("github repo: %s  id=%s" % (info.get("full_name"), repo_id))

    source = {
        "type": "github",
        "config": {
            "owner": OWNER,
            "repo_name": REPO,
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

    # Patch the existing project
    print("\nPATCH project with git source...")
    code, res = api(API, "/accounts/%s/pages/projects/%s" % (AID, PROJECT), cf,
                    method="PATCH", body={
                        "source": source,
                        "production_branch": "main",
                        "build_config": {
                            "build_command": "python3 build.py",
                            "destination_dir": "dist",
                            "root_dir": "",
                        },
                    })
    print("  HTTP %s" % code)
    if code not in (200, 201):
        print("  error: %s" % json.dumps(res.get("errors"))[:500])
        print()
        print("This usually means the Cloudflare GitHub App is not installed on the repo.")
        print("Open: https://dash.cloudflare.com/?to=/:account/pages/view-project/suraj-labs")
        print("Settings -> Builds & deployments -> Connect to Git -> GitHub")
        print("Install the app on Suraj-Codes/suraj-labs, then run this again.")
        return 1

    r = res.get("result") or {}
    print("  source: %s" % json.dumps(r.get("source"))[:300])
    print("  build : %s" % json.dumps(r.get("build_config"))[:200])
    print("  url   : %s" % r.get("canonical_deployment", {}).get("url"))

    with open(os.path.join(HERE, ".cf_source"), "w", encoding="utf-8") as f:
        f.write(json.dumps(source, indent=1))
    print("\nsaved source config to .cf_source")
    return 0


if __name__ == "__main__":
    sys.exit(main())
