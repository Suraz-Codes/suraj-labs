#!/usr/bin/env python3
"""validate.py - check the generated site for structural problems."""
import html.parser
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
DIST = os.path.join(ROOT, "dist")

VOID = {"meta", "link", "br", "img", "hr", "input", "source", "area", "base", "col",
        "embed", "param", "track", "wbr"}


class Checker(html.parser.HTMLParser):
    def __init__(self):
        super().__init__()
        self.stack = []
        self.err = []

    def handle_starttag(self, tag, attrs):
        if tag not in VOID:
            self.stack.append(tag)

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        if self.stack and self.stack[-1] == tag:
            self.stack.pop()
        elif tag in self.stack:
            while self.stack and self.stack.pop() != tag:
                pass
        else:
            self.err.append("stray </%s>" % tag)


def main():
    pages = []
    for dp, dn, fn in os.walk(DIST):
        for f in fn:
            if f.endswith(".html"):
                pages.append(os.path.join(dp, f))
    pages.sort()
    print("HTML pages: %d" % len(pages))

    problems = []
    jsonld_ok = 0
    for pg in pages:
        h = open(pg, encoding="utf-8").read()
        rel = os.path.relpath(pg, DIST).replace("\\", "/")
        c = Checker()
        c.feed(h)
        if c.err:
            problems.append((rel, "html: " + ", ".join(c.err[:3])))
        if c.stack:
            problems.append((rel, "unclosed: " + ",".join(c.stack[:4])))
        for label, needle in [
            ("title", "<title>"),
            ("meta description", 'name="description"'),
            ("canonical", 'rel="canonical"'),
            ("og:image", 'property="og:image"'),
            ("og:title", 'property="og:title"'),
            ("viewport", 'name="viewport"'),
            ("robots meta", 'name="robots"'),
            ("lang attr", '<html lang="en"'),
        ]:
            if needle not in h:
                problems.append((rel, "missing " + label))
        if "application/ld+json" in h:
            m = re.search(r'<script type="application/ld\+json">(.*?)</script>', h, re.S)
            if m:
                try:
                    json.loads(m.group(1))
                    jsonld_ok += 1
                except Exception as e:
                    problems.append((rel, "bad JSON-LD: %s" % str(e)[:60]))
            else:
                problems.append((rel, "JSON-LD block malformed"))
        # canonical must point at the right domain
        m = re.search(r'<link rel="canonical" href="([^"]+)"', h)
        if m:
            u = m.group(1)
            if ".com.npt" in u or u.count("/") < 3:
                problems.append((rel, "bad canonical: " + u))
        # no leftover template markers (skip code blocks and legitimate prose)
        prose = re.sub(r"<pre>.*?</pre>", "", h, flags=re.S)
        for bad in ["{{ad}}", "{{toc}}", "{{aff:", "YOUR NAME", "xxxxx"]:
            if bad in prose:
                problems.append((rel, "placeholder text: %s" % bad))

    print("JSON-LD blocks valid: %d" % jsonld_ok)

    print("\nGenerated files:")
    for f in ["sitemap.xml", "rss.xml", "robots.txt", "ads.txt", "404.html",
              "search-index.json", "og-default.png", "style.css", "app.js",
              "favicon.svg"]:
        p = os.path.join(DIST, f)
        print("  %-20s %s" % (f, ("%d bytes" % os.path.getsize(p)) if os.path.exists(p) else "MISSING"))

    sm = open(os.path.join(DIST, "sitemap.xml"), encoding="utf-8").read()
    urls = re.findall(r"<loc>(.*?)</loc>", sm)
    print("\nSitemap URLs: %d" % len(urls))
    bad = [u for u in urls if ".com.npt" in u]
    if bad:
        print("  MALFORMED: %s" % bad[:3])
    else:
        print("  all URLs well-formed")

    idx = json.load(open(os.path.join(DIST, "search-index.json"), encoding="utf-8"))
    print("Search index entries: %d" % len(idx))

    rss = open(os.path.join(DIST, "rss.xml"), encoding="utf-8").read()
    print("RSS items: %d" % rss.count("<item>"))

    total = sum(os.path.getsize(os.path.join(dp, f))
                for dp, dn, fn in os.walk(DIST) for f in fn)
    print("Total output size: %.1f KB" % (total / 1024))

    print("\nPROBLEMS: %d" % len(problems))
    for p, msg in problems[:25]:
        print("  %-42s %s" % (p, msg))
    if not problems:
        print("  none - site is structurally clean")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
