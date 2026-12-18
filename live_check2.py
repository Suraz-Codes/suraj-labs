#!/usr/bin/env python3
"""
live_check2.py - precise live verification with explicit diagnostics.

Prints the actual JSON-LD block found, and byte counts fetched, so a
"FAIL" can be distinguished from a checker bug.
"""
import json
import os
import re
import sys
import urllib.error
import urllib.request

BASE = os.environ.get("SITE_URL", "https://www.surajchaudhary.com.np")
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA,
                                               "Accept": "text/html,*/*"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.status, r.read(), dict(r.headers)


ROUTES = ["/", "/tools/", "/tools/claude-code/", "/tools/ollama/", "/plugins/",
          "/plugins/mcp-server/", "/blog/", "/blog/how-i-test-ai-tools/",
          "/about/", "/contact/", "/privacy/", "/affiliate-disclosure/",
          "/disclaimer/", "/tag/automation/"]

print("=" * 76)
print("LIVE JSON-LD + SEO VERIFICATION")
print("=" * 76)
print("%-40s %6s %8s %7s %7s %6s" % ("ROUTE", "HTTP", "BYTES", "JSONLD", "CANON", "H1"))
print("-" * 76)
problems = []
for r in ROUTES:
    try:
        code, raw, hdrs = get(BASE + r)
    except Exception as e:
        print("%-40s ERROR %s" % (r, str(e)[:40]))
        problems.append((r, "fetch: " + str(e)[:60]))
        continue
    html = raw.decode("utf-8", "replace")

    blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)
    nld = len(blocks)
    valid = False
    for b in blocks:
        try:
            json.loads(b)
            valid = True
        except Exception as e:
            problems.append((r, "invalid JSON-LD: %s" % str(e)[:50]))
    if blocks and not valid:
        nld = "INVALID"

    canon = re.search(r'<link rel="canonical" href="([^"]+)"', html)
    canon_ok = bool(canon and canon.group(1).startswith(BASE))
    h1s = re.findall(r"<h1[^>]*>", html, re.I)
    desc_ok = 'name="description"' in html
    og_ok = 'property="og:image"' in html
    lang_ok = '<html lang="en"' in html

    print("%-40s %6s %8d %7s %7s %6d"
          % (r, code, len(raw), nld, "OK" if canon_ok else "BAD", len(h1s)))
    if not (nld and valid):
        problems.append((r, "no valid JSON-LD"))
    if not canon_ok:
        problems.append((r, "canonical wrong/missing"))
    if not desc_ok:
        problems.append((r, "no meta description"))
    if not og_ok:
        problems.append((r, "no og:image"))
    if not lang_ok:
        problems.append((r, "lang not en"))
    if len(h1s) != 1:
        problems.append((r, "h1 count=%d" % len(h1s)))

print()
print("=" * 76)
print("BINARY ASSETS (byte-accurate)")
print("=" * 76)
for f in ["/og-default.png", "/favicon.svg", "/style.css", "/app.js"]:
    try:
        code, raw, hdrs = get(BASE + f)
        ctype = hdrs.get("Content-Type", "?")
        print("  %-22s %s  %8d bytes  %s" % (f, code, len(raw), ctype))
        if code != 200 or len(raw) == 0:
            problems.append((f, "asset problem"))
    except Exception as e:
        print("  %-22s ERROR %s" % (f, str(e)[:40]))
        problems.append((f, "asset error"))

print()
print("=" * 76)
print("JSON-LD CONTENT SAMPLES")
print("=" * 76)
for r in ["/tools/", "/about/"]:
    code, raw, _ = get(BASE + r)
    html = raw.decode("utf-8", "replace")
    m = re.search(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)
    if m:
        try:
            d = json.loads(m.group(1))
            types = [x.get("@type") for x in d.get("@graph", [d])]
            print("  %-16s types=%s" % (r, types))
        except Exception as e:
            print("  %-16s PARSE ERROR %s" % (r, e))

print()
if problems:
    print("PROBLEMS (%d):" % len(problems))
    for p, msg in problems:
        print("  %-40s %s" % (p, msg))
else:
    print("ALL CHECKS PASSED")
