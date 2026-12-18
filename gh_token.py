#!/usr/bin/env python3
"""
gh_token.py - extract the GitHub token from Git Credential Manager's store.

`git credential fill` hangs when helper-selector wants to prompt, so read
GCM's credential store directly instead. Never prints the token - it writes
it to a gitignored file and prints only metadata.

Locations checked (Windows):
  %LOCALAPPDATA%\\GitCredentialManager\\*\\git-credentials.db  (plaintext store)
  Windows Credential Manager via `cmdkey /list` (name only, no secret)
"""
import os
import re
import sqlite3
import subprocess
import sys

HOME = os.path.expanduser("~")
LOCAL = os.environ.get("LOCALAPPDATA", os.path.join(HOME, "AppData", "Local"))
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".gh_token")


def from_gcm_plaintext():
    base = os.path.join(LOCAL, "GitCredentialManager")
    if not os.path.isdir(base):
        return None
    for dp, dn, fn in os.walk(base):
        for f in fn:
            if f == "git-credentials.db":
                p = os.path.join(dp, f)
                try:
                    con = sqlite3.connect(p)
                    rows = con.execute(
                        "SELECT name, username, secret FROM git_credentials").fetchall()
                    con.close()
                    for name, user, secret in rows:
                        if "github" in (name or "").lower():
                            return user, secret
                except Exception as e:
                    print("  (gcm db read failed: %s)" % str(e)[:60])
    return None


def from_wincred():
    """Windows Credential Manager - retrieve secret via cmdkey is not possible;
    use PowerShell CredentialManager-free path: git credential-manager get with
    a forced helper."""
    return None


def from_gcm_get():
    """Force GCM specifically, bypassing helper-selector."""
    env = dict(os.environ)
    env["GIT_TERMINAL_PROMPT"] = "0"
    env["GCM_INTERACTIVE"] = "never"
    try:
        p = subprocess.run(
            ["git", "-c", "credential.helper=", "-c", "credential.helper=manager",
             "credential", "fill"],
            input="protocol=https\nhost=github.com\n\n", text=True,
            capture_output=True, env=env, timeout=30)
        for line in (p.stdout or "").split("\n"):
            if line.startswith("username="):
                user = line.split("=", 1)[1].strip()
            if line.startswith("password="):
                return user, line.split("=", 1)[1].strip()
    except subprocess.TimeoutExpired:
        print("  (gcm get timed out)")
    except Exception as e:
        print("  (gcm get failed: %s)" % str(e)[:60])
    return None


def main():
    result = None
    for label, fn in [("gcm plaintext db", from_gcm_plaintext),
                      ("gcm forced helper", from_gcm_get),
                      ("windows credman", from_wincred)]:
        print("checking %s..." % label)
        try:
            result = fn()
        except Exception as e:
            print("  error: %s" % str(e)[:70])
        if result:
            break

    if not result:
        print("TOKEN_NOT_FOUND")
        return 1

    user, token = result
    if not token:
        print("EMPTY_TOKEN")
        return 1

    with open(OUT, "w", encoding="utf-8") as f:
        f.write(token)
    print("token captured for user: %s (%d chars)" % (user, len(token)))
    print("written to: %s" % OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
