#!/usr/bin/env python3
"""
cf_save_token.py - store the Cloudflare Pages deploy token in Hermes .env.

Replaces any existing CLOUDFLARE_PAGES_TOKEN entry, appends if absent.
Never prints the token.
"""
import os
import re
import sys

HERMES = os.environ.get("HERMES_HOME", r"C:\Users\L O Q\AppData\Local\hermes")
ENV = os.path.join(HERMES, ".env")
KEY = "CLOUDFLARE_PAGES_TOKEN"

token = (sys.argv[1] if len(sys.argv) > 1 else "").strip()
if not token:
    print("usage: cf_save_token.py <token>")
    sys.exit(1)
if len(token) < 20:
    print("token looks too short")
    sys.exit(1)

os.makedirs(HERMES, exist_ok=True)
if os.path.exists(ENV):
    with open(ENV, encoding="utf-8") as f:
        lines = f.read().split("\n")
else:
    lines = []

out = []
replaced = False
for line in lines:
    if line.startswith(KEY + "="):
        out.append("%s=%s" % (KEY, token))
        replaced = True
    else:
        out.append(line)
if not replaced:
    while out and not out[-1].strip():
        out.pop()
    out.append("%s=%s" % (KEY, token))
    out.append("")

with open(ENV, "w", encoding="utf-8") as f:
    f.write("\n".join(out))

print("stored %s in %s (%d chars, replaced=%s)"
      % (KEY, ENV, len(token), replaced))
