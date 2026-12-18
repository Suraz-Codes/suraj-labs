#!/usr/bin/env python3
"""
live_check.py - verify the deployed site on the real domain.

Checks content correctness, SEO tags, structured data, and redirect chain.
"""
import json
import os
import re
import sys
import urllib.error
import urllib.request

BASE = os.environ.get("SITE_URL", "https://www.surajchaudhary.com.np")


def get(url):
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/131.0 Safari/537.36"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.status, r.read().decode("utf-8", "replace"), dict(r.headers)


def chain(url):
    """Follow redirects manually to show each hop."""
    hops = []
    cur = url
    for _ in range(6):
        req = urllib.request.Request(cur, headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/131.0 Safari/537.36"})
        opener = urllib.request.build_opener(NoRedirect)
        try:
            r = opener.open(req, timeout=25)
            hops.append((r.status, cur, ""))
            break
        except urllib.error.HTTPError as e:
            loc = e.headers.get("Location", "")
            hops.append((e.code, cur, loc))
            if not loc:
                break
            cur = urllib.parse.urljoin(cur, loc)
    return hops


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


import urllib.parse  # noqa: E402

print("=" * 72)
print("REDIRECT CHAIN")
print("=" * 72)
for start in ["https://surajchaudhary.com.np/", "http://surajchaudhary.com.np/",
              "http://www.surajchaudhary.com.np/", "https://www.surajchaudhary.com.np/"]:
    print("\n%s" % start)
    for code, url, loc in chain(start):
        print("   %s  %s" % (code, url))
        if loc:
            print("        -> %s" % loc)

print()
print("=" * 72)
print("CONTENT + SEO VERIFICATION (real domain)")
print("=" * 72)
routes = ["/", "/tools/", "/tools/claude-code/", "/tools/ollama/", "/plugins/",
          "/plugins/mcp-server/", "/blog/", "/blog/how-i-test-ai-tools/",
          "/about/", "/contact/", "/privacy/", "/affiliate-disclosure/",
          "/disclaimer/", "/tag/automation/"]
allok = True
for r in routes:
    try:
        code, html, hdrs = get(BASE + r)
    except Exception as e:
        print("  %-42s ERROR %s" % (r, str(e)[:50]))
        allok = False
        continue
    checks = []
    title = re.search(r"<title>(.*?)</title>", html, re.S)
    checks.append(("title", bool(title)))
    checks.append(("desc", 'name="description"' in html))
    checks.append(("canon", 'rel="canonical"' in html))
    checks.append(("og:image", 'property="og:image"' in html))
    checks.append(("jsonld", "application/ld+json" in html))
    checks.append(("lang=en", '<html lang="en"' in html))
    h1 = re.findall(r"<h1[^>]*>(.*?)</h1>", html, re.S)
    checks.append(("h1", len(h1) == 1))
    bad = [n for n, ok in checks if not ok]
    # canonical must point at the real domain
    m = re.search(r'<link rel="canonical" href="([^"]+)"', html)
    if m and not m.group(1).startswith("https://www.surajchaudhary.com.np"):
        bad.append("canon-domain")
    status = "OK" if not bad else "FAIL:" + ",".join(bad)
    if bad:
        allok = False
    print("  %-42s %s  %s" % (r, code, status))

print()
print("=" * 72)
print("ASSETS + GENERATED FILES")
print("=" * 72)
for f in ["/style.css", "/app.js", "/og-default.png", "/favicon.svg",
          "/search-index.json", "/sitemap.xml", "/rss.xml", "/robots.txt", "/ads.txt"]:
    try:
        code, body, hdrs = get(BASE + f)
        print("  %-24s %s  %d bytes" % (f, code, len(body.encode())))
    except Exception as e:
        print("  %-24s ERROR %s" % (f, str(e)[:40]))
        allok = False

print()
print("=" * 72)
print("CONTENT SPOT CHECKS")
print("=" * 72)
code, html, _ = get(BASE + "/")
for needle, label in [("Suraj Labs", "brand name"),
                      ("AI tools and plugins worth your time", "hero headline"),
                      ("8", "tool count"),
                      ("Browse the tools", "CTA"),
                      ("Get new tools in your inbox", "newsletter block")]:
    print("  %-24s %s" % (label, "FOUND" if needle in html else "*** MISSING ***"))
    if needle not in html:
        allok = False

code, html, _ = get(BASE + "/tools/claude-code/")
for needle, label in [("Claude Code", "tool title"),
                      ("npm install -g @anthropic-ai/claude-code", "code block"),
                      ("On this page", "TOC"),
                      ("Related", "related section")]:
    print("  %-24s %s" % (label, "FOUND" if needle in html else "*** MISSING ***"))
    if needle not in html:
        allok = False

print()
print("RESULT: %s" % ("ALL CHECKS PASSED" if allok else "SOME CHECKS FAILED"))
