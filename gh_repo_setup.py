#!/usr/bin/env python3
"""
gh_repo_setup.py - create the GitHub repo and push the local project.

Uses the token from git's credential store (written by the device flow).
Never prints the token.

Usage:
  python gh_repo_setup.py <repo-name> [--private|--public]
"""
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request

REPO_DIR = os.path.dirname(os.path.abspath(__file__))
UA = "hermes-repo-setup"


def get_token():
    """Read the token from git's credential store without printing it."""
    env = dict(os.environ)
    # force a specific helper so we don't trigger an interactive prompt
    env["GIT_TERMINAL_PROMPT"] = "0"
    p = subprocess.run(["git", "credential", "fill"], input="protocol=https\nhost=github.com\n\n",
                       text=True, capture_output=True, env=env, timeout=30)
    for line in (p.stdout or "").split("\n"):
        if line.startswith("password="):
            return line.split("=", 1)[1].strip()
    return None


def api(path, token, method="GET", body=None):
    h = {"Authorization": "Bearer " + token, "Accept": "application/vnd.github+json",
         "User-Agent": UA, "Content-Type": "application/json"}
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request("https://api.github.com" + path, data=data, method=method, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            return r.status, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode())
        except Exception:
            return e.code, {"message": str(e)[:200]}
    except Exception as e:
        return 0, {"message": str(e)[:200]}


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        print("usage: gh_repo_setup.py <repo-name> [--private|--public]")
        return 1
    repo = args[0]
    private = "--private" in sys.argv

    token = get_token()
    if not token:
        print("NO_TOKEN_IN_CREDENTIAL_STORE")
        return 1
    print("token found in credential store (%d chars)" % len(token))

    code, user = api("/user", token)
    if code != 200:
        print("API_AUTH_FAILED (%s): %s" % (code, json.dumps(user)[:200]))
        return 1
    login = user.get("login")
    print("authenticated as: %s (%s)" % (login, user.get("name", "?")))
    print("public repos  : %s" % user.get("public_repos"))
    print("private repos : %s" % user.get("total_private_repos") if "total_private_repos" in user else "")

    # create the repo
    body = {
        "name": repo,
        "description": "AI tools, plugins and workflows worth your time - a zero-dependency static site.",
        "private": private,
        "auto_init": False,
        "has_issues": True,
        "has_projects": False,
        "has_wiki": False,
    }
    code, res = api("/user/repos", token, method="POST", body=body)
    if code == 201:
        print("repo created: %s (%s)" % (res.get("full_name"), "private" if res.get("private") else "public"))
    elif code == 422 and "already exists" in json.dumps(res).lower():
        print("repo already exists: %s" % res.get("errors", [{}])[0].get("message", "")[:120])
    else:
        print("CREATE_FAILED (%s): %s" % (code, json.dumps(res)[:300]))
        return 1

    remote_url = "https://github.com/%s/%s.git" % (login, repo)

    # set the remote
    subprocess.run(["git", "remote", "remove", "origin"], cwd=REPO_DIR, capture_output=True)
    r = subprocess.run(["git", "remote", "add", "origin", remote_url], cwd=REPO_DIR,
                       capture_output=True, text=True)
    if r.returncode != 0:
        print("REMOTE_FAILED: %s" % r.stderr[:200])
        return 1
    print("remote set: origin -> %s" % remote_url)

    # push main
    r = subprocess.run(["git", "push", "-u", "origin", "main"], cwd=REPO_DIR,
                       capture_output=True, text=True, timeout=180,
                       env=dict(os.environ, GIT_TERMINAL_PROMPT="0"))
    print(r.stdout[-800:])
    if r.returncode != 0:
        print("PUSH_FAILED: %s" % r.stderr[-500:])
        return 1
    print("PUSH_OK")

    # verify by reading the repo back
    code, repo_info = api("/repos/%s/%s" % (login, repo), token)
    if code == 200:
        print("\nverified from API:")
        print("  full_name    : %s" % repo_info.get("full_name"))
        print("  visibility   : %s" % ("private" if repo_info.get("private") else "public"))
        print("  default_branch: %s" % repo_info.get("default_branch"))
        print("  html_url     : %s" % repo_info.get("html_url"))
        print("  size         : %s KB" % repo_info.get("size"))
    code, commits = api("/repos/%s/%s/commits?per_page=5" % (login, repo), token)
    if code == 200:
        print("  commits      :")
        for c in commits:
            print("     %s  %s" % (c.get("sha", "")[:8], (c.get("commit", {}).get("message") or "").split("\n")[0][:70]))

    with open(os.path.join(REPO_DIR, ".gh_repo"), "w", encoding="utf-8") as f:
        f.write("%s\n%s\n%s\n" % (login, repo, remote_url))
    print("\nsaved repo info to .gh_repo")
    return 0


if __name__ == "__main__":
    sys.exit(main())
