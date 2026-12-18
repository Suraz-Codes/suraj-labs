#!/usr/bin/env python3
"""
gh_device_login.py - GitHub OAuth device flow, stdlib only.

Prints a device code for the user to enter at https://github.com/login/device,
polls until authorised, then stores the token in git's credential store.

The token is never printed to stdout.
"""
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request

CLIENT_ID = "178c6fc778ccc68e1d6a"  # GitHub CLI public OAuth client
SCOPE = "repo,read:org,gist,workflow"
DEVICE_URL = "https://github.com/login/device/code"
TOKEN_URL = "https://github.com/login/oauth/access_token"
UA = "GitHub CLI (hermes-device-flow)"


def post(url, data):
    body = urllib.parse.urlencode(data).encode()
    req = urllib.request.Request(url, data=body, headers={
        "Accept": "application/json", "User-Agent": UA,
        "Content-Type": "application/x-www-form-urlencoded"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())


import urllib.parse  # noqa: E402

state = {"code": None, "user": None}


def main():
    resp = post(DEVICE_URL, {"client_id": CLIENT_ID, "scope": SCOPE})
    device_code = resp.get("device_code")
    user_code = resp.get("user_code")
    interval = resp.get("interval", 5)
    expires_in = resp.get("expires_in", 900)
    if not device_code or not user_code:
        print("ERROR: could not start device flow: %s" % json.dumps(resp)[:200])
        return 1

    print("=" * 66)
    print("  GITHUB AUTHORISATION REQUIRED")
    print("=" * 66)
    print()
    print("  1. Open this page in your browser:")
    print()
    print("       https://github.com/login/device")
    print()
    print("  2. Enter this one-time code:")
    print()
    print("       >>> %s <<<" % user_code)
    print()
    print("  3. Sign in to GitHub (if needed) and click Authorise")
    print()
    print("  Waiting for authorisation (up to %d minutes)..." % (expires_in // 60))
    print("=" * 66)
    sys.stdout.flush()

    deadline = time.time() + expires_in
    while time.time() < deadline:
        time.sleep(interval)
        try:
            poll = post(TOKEN_URL, {
                "client_id": CLIENT_ID,
                "device_code": device_code,
                "grant_type": "urn:ietf:params:oauth:grant-type:device_code"})
        except urllib.error.HTTPError:
            continue
        except Exception as e:
            # transient network resets during long polling are common - keep going
            print("  (retry after network hiccup: %s)" % str(e)[:60])
            sys.stdout.flush()
            continue
        if "access_token" in poll:
            token = poll["access_token"]
            # identify the user
            req = urllib.request.Request("https://api.github.com/user",
                                         headers={"Authorization": "Bearer " + token,
                                                  "User-Agent": UA,
                                                  "Accept": "application/vnd.github+json"})
            with urllib.request.urlopen(req, timeout=30) as r:
                user = json.loads(r.read().decode())
            login = user.get("login")
            # store in git's credential store
            cred = "protocol=https\nhost=github.com\nusername=%s\npassword=%s\n\n" % (login, token)
            proc = subprocess.run(["git", "credential", "approve"],
                                  input=cred, text=True, capture_output=True)
            print()
            print("AUTHORISED as: %s" % login)
            print("credential store: %s" % ("ok" if proc.returncode == 0 else "FAILED"))
            with open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                   ".gh_login"), "w", encoding="utf-8") as f:
                f.write(login)
            return 0
        err = poll.get("error")
        if err == "authorization_pending":
            continue
        if err == "slow_down":
            interval += 5
            continue
        if err == "expired_token":
            print("\nCODE EXPIRED - run this again for a fresh code.")
            return 1
        if err == "access_denied":
            print("\nAUTHORISATION DENIED by user.")
            return 1
        print("\nUNEXPECTED: %s" % json.dumps(poll)[:200])
        return 1
    print("\nTIMED OUT waiting for authorisation.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
