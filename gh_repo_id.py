#!/usr/bin/env python3
"""gh_repo_id.py - resolve the repo id for the Cloudflare Pages source config."""
import json
import os
import sys
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
TOKEN = open(os.path.join(HERE, ".gh_token"), encoding="utf-8").read().strip()
TARGET = "suraj-labs"


def get(path, accept="application/vnd.github+json"):
    h = {"Authorization": "Bearer " + TOKEN, "Accept": accept, "User-Agent": "hermes"}
    req = urllib.request.Request("https://api.github.com" + path, headers=h)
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


def find_repos():
    """Walk every repo listing route until the target appears."""
    for path in ["/user/repos?per_page=100&affiliation=owner,collaborator,organization_member",
                 "/user/repos?per_page=100",
                 "/user/repos",
                 "/users/%s/repos?per_page=100" % "Suraz-Codes"]:
        code, d = get(path)
        print("  GET %-70s -> %s" % (path[:70], code))
        if code != 200:
            continue
        if isinstance(d, list):
            for r in d:
                name = r.get("full_name") or ""
                print("       %s | id=%s" % (name, r.get("id")))
                if name.split("/")[-1].lower() == TARGET.lower():
                    return r
    return None


def main():
    print("resolving repo id...")
    repo = find_repos()
    if not repo:
        print("NOT_FOUND")
        return 1
    rid = str(repo.get("id"))
    print("\nFOUND: %s id=%s" % (repo.get("full_name"), rid))
    with open(os.path.join(HERE, ".gh_repo_id"), "w", encoding="utf-8") as f:
        f.write("%s\n%s\n%s\n" % (repo.get("owner", {}).get("login", "Suraj-Codes"),
                                  repo.get("name"), rid))
    print("saved to .gh_repo_id")
    return 0


if __name__ == "__main__":
    sys.exit(main())
