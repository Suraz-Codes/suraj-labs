#!/usr/bin/env python3
"""
gh_repo_setup2.py - create the GitHub repo and push the local project.

Reads the token from the gitignored .gh_token file written by gh_token.py.
Never prints the token.
"""
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
UA = "hermes-repo-setup"


def get_token():
    p = os.path.join(HERE, ".gh_token")
    if not os.path.exists(p):
        return None
    t = open(p, encoding="utf-8").read().strip()
    return t or None


def api(path, token, method="GET", body=None):
    h = {"Authorization": "Bearer " + token, "Accept": "application/vnd.github+json",
         "User-Agent": UA, "Content-Type": "application/json"}
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request("https://api.github.com" + path, data=data,
                                 method=method, headers=h)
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
        print("usage: gh_repo_setup2.py <repo-name> [--private]")
        return 1
    repo = args[0]
    private = "--private" in sys.argv

    token = get_token()
    if not token:
        print("NO_TOKEN - run gh_token.py first")
        return 1
    print("token loaded (%d chars)" % len(token))

    code, user = api("/user", token)
    if code != 200:
        print("API_AUTH_FAILED (%s): %s" % (code, json.dumps(user)[:200]))
        return 1
    login = user.get("login")
    print("authenticated as: %s (%s)" % (login, user.get("name", "?")))
    print("  public repos : %s" % user.get("public_repos"))
    print("  followers    : %s" % user.get("followers"))
    print("  account type : %s" % user.get("type"))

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
        print("repo created: %s (%s)" % (res.get("full_name"),
                                         "private" if res.get("private") else "public"))
    elif code == 422 and "already exists" in json.dumps(res).lower():
        print("repo already exists")
    else:
        print("CREATE_FAILED (%s): %s" % (code, json.dumps(res)[:300]))
        return 1

    remote_url = "https://github.com/%s/%s.git" % (login, repo)
    subprocess.run(["git", "remote", "remove", "origin"], cwd=HERE, capture_output=True)
    r = subprocess.run(["git", "remote", "add", "origin", remote_url], cwd=HERE,
                       capture_output=True, text=True)
    if r.returncode != 0:
        print("REMOTE_FAILED: %s" % r.stderr[:200])
        return 1
    print("remote set: origin -> %s" % remote_url)

    # push using the token via an env-scoped credential helper (no interactive prompt)
    env = dict(os.environ)
    env["GIT_TERMINAL_PROMPT"] = "0"
    env["GCM_INTERACTIVE"] = "never"
    helper = "helper=!f() { echo username=%s; echo password=%s; }; f" % (login, token)
    cmd = ["git", "-c", "credential.helper=", "-c", "credential." + helper,
           "push", "-u", "origin", "main"]
    r = subprocess.run(cmd, cwd=HERE, capture_output=True, text=True, timeout=240, env=env)
    if r.stdout:
        print(r.stdout[-700:])
    if r.returncode != 0:
        print("PUSH_FAILED: %s" % r.stderr[-500:])
        return 1
    print("PUSH_OK")

    code, info = api("/repos/%s/%s" % (login, repo), token)
    if code == 200:
        print("\nverified from API:")
        print("  full_name     : %s" % info.get("full_name"))
        print("  visibility    : %s" % ("private" if info.get("private") else "public"))
        print("  default_branch: %s" % info.get("default_branch"))
        print("  html_url      : %s" % info.get("html_url"))
        print("  size          : %s KB" % info.get("size"))
    code, commits = api("/repos/%s/%s/commits?per_page=5" % (login, repo), token)
    if code == 200:
        print("  commits:")
        for c in commits:
            msg = (c.get("commit", {}).get("message") or "").split("\n")[0]
            print("     %s  %s" % (c.get("sha", "")[:8], msg[:68]))

    with open(os.path.join(HERE, ".gh_repo"), "w", encoding="utf-8") as f:
        f.write("%s\n%s\n%s\n" % (login, repo, remote_url))
    print("\nsaved repo info to .gh_repo")
    return 0


if __name__ == "__main__":
    sys.exit(main())
