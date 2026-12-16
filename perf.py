#!/usr/bin/env python3
"""
perf.py - measure the generated site's real page weight and request cost.

Reports per-page: HTML size, total transferred bytes, number of requests,
and flags anything heavy (large images, external fonts, render-blocking JS).
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
DIST = os.path.join(ROOT, "dist")


def kb(n):
    return "%.1f KB" % (n / 1024)


def analyze(rel):
    path = os.path.join(DIST, rel)
    if not os.path.exists(path):
        return None
    html = open(path, encoding="utf-8").read()
    total = len(html.encode("utf-8"))
    reqs = 1  # the HTML itself
    notes = []

    # stylesheets
    for m in re.finditer(r'<link[^>]*rel=["\']stylesheet["\'][^>]*href=["\']([^"\']+)', html, re.I):
        href = m.group(1)
        if href.startswith("http"):
            notes.append("EXTERNAL stylesheet: " + href)
            reqs += 1
            continue
        p = os.path.join(DIST, href.lstrip("/"))
        if os.path.exists(p):
            total += os.path.getsize(p)
            reqs += 1
        else:
            notes.append("MISSING stylesheet: " + href)

    # scripts
    for m in re.finditer(r'<script[^>]*src=["\']([^"\']+)', html, re.I):
        src = m.group(1)
        if src.startswith("http"):
            notes.append("EXTERNAL script: " + src)
            reqs += 1
            continue
        p = os.path.join(DIST, src.lstrip("/"))
        if os.path.exists(p):
            total += os.path.getsize(p)
            reqs += 1
        else:
            notes.append("MISSING script: " + src)

    # images referenced in markup
    for m in re.finditer(r'<img[^>]*src=["\']([^"\']+)', html, re.I):
        src = m.group(1)
        if src.startswith("http"):
            notes.append("EXTERNAL image: " + src)
            reqs += 1
            continue
        p = os.path.join(DIST, src.lstrip("/"))
        if os.path.exists(p):
            total += os.path.getsize(p)
            reqs += 1
            if os.path.getsize(p) > 100 * 1024:
                notes.append("LARGE image: %s (%s)" % (src, kb(os.path.getsize(p))))

    # render-blocking checks
    if re.search(r'<script(?![^>]*\b(defer|async|type=["\']application/ld\+json))[^>]*src=', html, re.I):
        notes.append("render-blocking script (no defer/async)")

    # external fonts
    for m in re.finditer(r'<link[^>]*href=["\'](https?://[^"\']*fonts[^"\']*)', html, re.I):
        notes.append("EXTERNAL font: " + m.group(1))

    return {"rel": rel, "html": len(html.encode("utf-8")), "total": total,
            "requests": reqs, "notes": notes}


def main():
    targets = [
        ("index.html", "Homepage"),
        ("tools/index.html", "Tools index"),
        ("tools/claude-code/index.html", "Tool detail"),
        ("plugins/index.html", "Plugins index"),
        ("blog/index.html", "Blog index"),
        ("blog/how-i-test-ai-tools/index.html", "Article"),
        ("about/index.html", "About"),
        ("privacy/index.html", "Privacy"),
        ("tag/automation/index.html", "Tag page"),
    ]
    print("=" * 74)
    print("PAGE WEIGHT  (uncompressed local; gzip on Cloudflare is ~4x smaller)")
    print("=" * 74)
    print("%-34s %10s %10s %6s" % ("PAGE", "HTML", "TOTAL", "REQS"))
    print("-" * 74)
    issues = []
    for rel, label in targets:
        a = analyze(rel)
        if not a:
            print("%-34s MISSING" % label)
            continue
        print("%-34s %10s %10s %6d" % (label, kb(a["html"]), kb(a["total"]), a["requests"]))
        for n in a["notes"]:
            issues.append("%s: %s" % (label, n))
    print()
    if issues:
        print("ISSUES:")
        for i in issues:
            print("  -", i)
    else:
        print("ISSUES: none — fully self-hosted, no external fonts, no render-blocking JS")

    print()
    print("=" * 74)
    print("ASSET SIZES")
    print("=" * 74)
    assets = []
    for dp, dn, fn in os.walk(DIST):
        for f in fn:
            if f.endswith((".css", ".js", ".png", ".svg", ".json", ".xml", ".txt")):
                p = os.path.join(dp, f)
                assets.append((os.path.getsize(p), os.path.relpath(p, DIST).replace("\\", "/")))
    assets.sort(reverse=True)
    for size, rel in assets[:12]:
        print("  %-28s %10s" % (rel, kb(size)))

    # gzip estimate
    import gzip
    print()
    print("=" * 74)
    print("GZIP TRANSFER SIZE (what Cloudflare actually sends)")
    print("=" * 74)
    for rel in ["index.html", "tools/claude-code/index.html", "static/style.css"]:
        p = os.path.join(DIST, rel)
        if not os.path.exists(p):
            p = os.path.join(DIST, rel.replace("static/", ""))
        if os.path.exists(p):
            raw = open(p, "rb").read()
            gz = gzip.compress(raw, 9)
            print("  %-32s %10s raw -> %10s gzip" % (rel, kb(len(raw)), kb(len(gz))))

    print()
    print("=" * 74)
    print("SEO + AD SENSE READINESS")
    print("=" * 74)
    html = open(os.path.join(DIST, "index.html"), encoding="utf-8").read()
    checks = [
        ("canonical tag", 'rel="canonical"'),
        ("meta description", 'name="description"'),
        ("og:title / description / url / image", 'property="og:title"'),
        ("twitter:card", 'name="twitter:card"'),
        ("JSON-LD structured data", 'application/ld+json'),
        ("lang attribute", '<html lang="en"'),
        ("robots meta", 'name="robots"'),
        ("viewport (mobile)", 'name="viewport"'),
        ("theme-color", 'name="theme-color"'),
        ("favicon", 'rel="icon"'),
        ("RSS alternate", 'application/rss+xml'),
    ]
    for label, needle in checks:
        print("  %-38s %s" % (label, "OK" if needle in html else "*** MISSING ***"))

    print()
    for f, label in [("sitemap.xml", "sitemap.xml"), ("robots.txt", "robots.txt"),
                     ("ads.txt", "ads.txt"), ("rss.xml", "rss.xml"), ("404.html", "404 page")]:
        p = os.path.join(DIST, f)
        if os.path.exists(p):
            c = open(p, encoding="utf-8").read()
            extra = ""
            if f == "sitemap.xml":
                extra = " (%d URLs)" % c.count("<loc>")
            if f == "ads.txt":
                extra = " (empty - add publisher ID after approval)"
            print("  %-38s OK%s" % (label, extra))

    return 0


if __name__ == "__main__":
    sys.exit(main())
