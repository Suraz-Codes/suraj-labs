#!/usr/bin/env python3
"""
build.py - Zero-dependency static site generator for the AI Tools & Plugins site.

Requires: Python 3.8+ standard library only. No pip, no npm, no node_modules.

Workflow:
    1. Edit/add Markdown in content/
    2. python build.py
    3. Upload dist/ to Cloudflare Pages (drag & drop) or push to git

Features:
  - Markdown -> HTML (headings, lists, tables, code fences, blockquotes, inline fmt)
  - YAML-lite front matter (title, description, date, tags, type, draft, affiliate, ...)
  - Collections: posts, tools, plugins, pages
  - Drafts excluded from output, sitemap and RSS
  - Per-tag index pages
  - SEO: canonical, Open Graph, Twitter cards, JSON-LD (Article/Breadcrumb/ItemList/Person)
  - sitemap.xml, rss.xml, robots.txt, ads.txt, 404.html
  - Client-side search over a generated JSON index
  - Affiliate link helper: {{aff:key}}  |  Ad slot marker: {{ad}}  |  TOC: {{toc}}
"""
import json
import os
import re
import shutil
import sys
import time
from datetime import date, datetime
from html import escape

ROOT = os.path.dirname(os.path.abspath(__file__))
CONTENT = os.path.join(ROOT, "content")
STATIC = os.path.join(ROOT, "static")
DIST = os.path.join(ROOT, "dist")
OG_DIR = os.path.join(ROOT, "_og")

# ----------------------------------------------------------------------------
# config
# ----------------------------------------------------------------------------
def load_config():
    with open(os.path.join(ROOT, "site.config.json"), encoding="utf-8") as f:
        return json.load(f)


CFG = load_config()
SITE = CFG["site"]
AFF = CFG.get("affiliates", {})
NAV = CFG.get("nav", [])


# ----------------------------------------------------------------------------
# markdown
# ----------------------------------------------------------------------------
def inline(text):
    """Inline markdown -> HTML."""
    stash = []

    def keep_code(m):
        stash.append("<code>" + escape(m.group(1)) + "</code>")
        return "\x00%d\x00" % (len(stash) - 1)

    text = re.sub(r"`([^`]+)`", keep_code, text)

    # images before links
    def img_sub(m):
        alt, src = m.group(1), m.group(2)
        return '<img src="%s" alt="%s" loading="lazy" decoding="async">' % (
            escape(src), escape(alt))

    text = re.sub(r"!\[([^\]]*)\]\(([^)\s]+)\)", img_sub, text)

    def link_sub(m):
        label, href = m.group(1), m.group(2)
        ext = href.startswith("http")
        attrs = ' target="_blank" rel="noopener noreferrer"' if ext else ""
        if "sponsored" in href:
            attrs = ' target="_blank" rel="nofollow sponsored noopener"'
        return '<a href="%s"%s>%s</a>' % (escape(href), attrs, label)

    text = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", link_sub, text)

    # affiliate helper
    def aff_sub(m):
        key = m.group(1)
        a = AFF.get(key)
        if not a:
            return "[affiliate:%s]" % key
        return ('<a class="aff-link" href="%s" target="_blank" rel="nofollow sponsored noopener">'
                '%s</a>') % (escape(a["url"]), escape(a.get("label", key)))

    text = re.sub(r"\{\{aff:([a-zA-Z0-9_\-]+)\}\}", aff_sub, text)

    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<![\*\w])\*([^*\n]+)\*(?!\w)", r"<em>\1</em>", text)
    text = re.sub(r"~~([^~]+)~~", r"<del>\1</del>", text)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)

    def restore(m):
        return stash[int(m.group(1))]

    text = re.sub(r"\x00(\d+)\x00", restore, text)
    return text


def md_to_html(md):
    """Block-level markdown -> HTML."""
    md = md.replace("\r\n", "\n")
    lines = md.split("\n")
    out = []
    i = 0
    n = len(lines)

    while i < n:
        line = lines[i]

        # fenced code
        if line.strip().startswith("```"):
            lang = line.strip()[3:].strip()
            i += 1
            buf = []
            while i < n and not lines[i].strip().startswith("```"):
                buf.append(lines[i])
                i += 1
            i += 1
            cls = ' class="lang-%s"' % escape(lang) if lang else ""
            out.append("<pre><code%s>%s</code></pre>" % (cls, escape("\n".join(buf))))
            continue

        # blank
        if not line.strip():
            i += 1
            continue

        # heading
        m = re.match(r"^(#{1,6})\s+(.*)$", line)
        if m:
            lvl = len(m.group(1))
            txt = inline(m.group(2).strip())
            slug = re.sub(r"[^a-z0-9]+", "-", m.group(2).lower()).strip("-")
            out.append('<h%d id="%s">%s</h%d>' % (lvl, escape(slug), txt, lvl))
            i += 1
            continue

        # hr
        if re.match(r"^\s*(-{3,}|\*{3,}|_{3,})\s*$", line):
            out.append("<hr>")
            i += 1
            continue

        # blockquote
        if line.strip().startswith(">"):
            buf = []
            while i < n and lines[i].strip().startswith(">"):
                buf.append(re.sub(r"^\s*>\s?", "", lines[i]))
                i += 1
            inner = md_to_html("\n".join(buf))
            out.append('<blockquote class="note">%s</blockquote>' % inner)
            continue

        # table
        if line.strip().startswith("|") and i + 1 < n and re.match(r"^\s*\|[\s:\-|]+\|\s*$", lines[i + 1]):
            def cells(row):
                return [c.strip() for c in row.strip().strip("|").split("|")]
            head = cells(line)
            i += 2
            body = []
            while i < n and lines[i].strip().startswith("|"):
                body.append(cells(lines[i]))
                i += 1
            th = "".join("<th>%s</th>" % inline(c) for c in head)
            trs = []
            for row in body:
                trs.append("<tr>%s</tr>" % "".join("<td>%s</td>" % inline(c) for c in row))
            out.append('<div class="table-wrap"><table><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>'
                       % (th, "".join(trs)))
            continue

        # lists
        if re.match(r"^\s*[-*+]\s+", line) or re.match(r"^\s*\d+[.)]\s+", line):
            ordered = bool(re.match(r"^\s*\d+[.)]\s+", line))
            items = []
            while i < n and (re.match(r"^\s*[-*+]\s+", lines[i]) or re.match(r"^\s*\d+[.)]\s+", lines[i])):
                item = re.sub(r"^\s*(?:[-*+]|\d+[.)])\s+", "", lines[i])
                items.append(item)
                i += 1
                # continuation lines (indented) belong to previous item
                while i < n and lines[i].startswith(("  ", "\t")) and lines[i].strip():
                    items[-1] += " " + lines[i].strip()
                    i += 1
            tag = "ol" if ordered else "ul"
            lis = "".join("<li>%s</li>" % inline(it) for it in items)
            out.append("<%s>%s</%s>" % (tag, lis, tag))
            continue

        # paragraph
        buf = []
        while i < n and lines[i].strip() and not re.match(
                r"^\s*(#{1,6}\s|```|>|\||[-*+]\s|\d+[.)]\s)", lines[i]):
            buf.append(lines[i].strip())
            i += 1
        if buf:
            para = " ".join(buf)
            if para.strip() == "{{ad}}":
                out.append('<div class="ad-slot"><span class="ad-label">Advertisement</span>'
                           '<div class="ad-placeholder">AdSense slot</div></div>')
            elif para.strip() == "{{toc}}":
                out.append("<!--TOC-->")
            else:
                out.append("<p>%s</p>" % inline(para))

    return "\n".join(out)


# ----------------------------------------------------------------------------
# front matter
# ----------------------------------------------------------------------------
def parse_front_matter(text):
    meta = {}
    if not text.startswith("---"):
        return meta, text
    end = text.find("\n---", 3)
    if end == -1:
        return meta, text
    raw = text[3:end]
    body = text[end + 4:].lstrip("\n")
    for line in raw.split("\n"):
        if ":" not in line:
            continue
        key, val = line.split(":", 1)
        key = key.strip().lower()
        val = val.strip()
        if val.startswith("[") and val.endswith("]"):
            meta[key] = [v.strip().strip("\"'") for v in val[1:-1].split(",") if v.strip()]
        elif val.lower() in ("true", "false"):
            meta[key] = val.lower() == "true"
        else:
            meta[key] = val.strip("\"'")
    return meta, body


def read_docs(folder):
    """Return list of (slug, meta, body_md)."""
    d = os.path.join(CONTENT, folder)
    if not os.path.isdir(d):
        return []
    out = []
    for fn in sorted(os.listdir(d)):
        if not fn.endswith(".md"):
            continue
        with open(os.path.join(d, fn), encoding="utf-8") as f:
            meta, body = parse_front_matter(f.read())
        slug = fn[:-3]
        out.append((slug, meta, body))
    return out


# ----------------------------------------------------------------------------
# helpers
# ----------------------------------------------------------------------------
def titlecase(s):
    """'AI Model' stays 'AI Model'; 'ai model' becomes 'AI Model'."""
    if not s:
        return s
    if s.isupper() or (len(s) <= 4 and s.lower() in
                        ("ai", "ml", "seo", "api", "llm", "ux", "ui", "ctf", "n8n")):
        return s.upper() if s.islower() else s
    return s[0].upper() + s[1:]


def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def excerpt(md, length=170):
    text = re.sub(r"```.*?```", "", md, flags=re.S)
    text = re.sub(r"[#*_>`|\[\]()]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:length].rsplit(" ", 1)[0] + ("..." if len(text) > length else "")


def word_count(md):
    text = re.sub(r"```.*?```", "", md, flags=re.S)
    return len([w for w in re.split(r"\s+", text) if w])


def reading_time(md):
    return max(1, round(word_count(md) / 220))


def fmt_date(d):
    if not d:
        return ""
    try:
        return datetime.strptime(str(d), "%Y-%m-%d").strftime("%B %d, %Y")
    except ValueError:
        return str(d)


def iso_date(d):
    try:
        return datetime.strptime(str(d), "%Y-%m-%d").strftime("%Y-%m-%d")
    except Exception:
        return ""


def add_toc(html):
    heads = re.findall(r'<h([23]) id="([^"]+)">(.*?)</h\1>', html)
    if len(heads) < 3:
        return html
    items = "".join('<li class="toc-l%s"><a href="#%s">%s</a></li>' % (lvl, sid, txt)
                    for lvl, sid, txt in heads)
    toc = ('<nav class="toc"><div class="toc-title">On this page</div><ul>%s</ul></nav>' % items)
    if "<!--TOC-->" in html:
        return html.replace("<!--TOC-->", toc)
    # no explicit marker: insert after the first paragraph
    m = re.search(r"</p>\s*", html)
    if m:
        return html[:m.end()] + "\n" + toc + html[m.end():]
    return toc + html


# ----------------------------------------------------------------------------
# templates
# ----------------------------------------------------------------------------
def icon(name):
    paths = {
        "home": '<path d="M3 10.5 12 3l9 7.5"/><path d="M5 9.5V21h14V9.5"/>',
        "tools": '<path d="M14.7 6.3a4 4 0 0 0 5 5L21 21H3l9.7-9.7a4 4 0 0 0 2-5z"/>',
        "plug": '<path d="M9 2v6M15 2v6"/><path d="M6 8h12v4a6 6 0 0 1-12 0z"/><path d="M12 18v4"/>',
        "blog": '<path d="M4 4h16v16H4z"/><path d="M8 8h8M8 12h8M8 16h5"/>',
        "about": '<circle cx="12" cy="8" r="4"/><path d="M4 21c0-4 3.6-6 8-6s8 2 8 6"/>',
        "search": '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>',
        "sun": '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M2 12h2M20 12h2M5 5l1.5 1.5M17.5 17.5 19 19M19 5l-1.5 1.5M6.5 17.5 5 19"/>',
        "moon": '<path d="M21 13A9 9 0 1 1 11 3a7 7 0 0 0 10 10z"/>',
        "arrow": '<path d="M5 12h14M13 6l6 6-6 6"/>',
        "star": '<path d="m12 3 2.7 5.6 6.1.9-4.4 4.3 1 6.1-5.4-2.9-5.4 2.9 1-6.1L3.2 9.5l6.1-.9z"/>',
        "check": '<path d="m5 13 4 4L19 7"/>',
        "link": '<path d="M10 13a5 5 0 0 0 7 0l3-3a5 5 0 0 0-7-7l-1 1"/><path d="M14 11a5 5 0 0 0-7 0l-3 3a5 5 0 0 0 7 7l1-1"/>',
        "rss": '<path d="M4 11a9 9 0 0 1 9 9M4 4a16 16 0 0 1 16 16"/><circle cx="5" cy="19" r="2"/>',
        "mail": '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 7 9 6 9-6"/>',
        "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
        "tag": '<path d="M3 12V3h9l9 9-9 9z"/><circle cx="7.5" cy="7.5" r="1.5"/>',
        "external": '<path d="M14 4h6v6"/><path d="M20 4 10 14"/><path d="M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5"/>',
        "code": '<path d="m8 6-6 6 6 6M16 6l6 6-6 6"/>',
        "shield": '<path d="M12 3 4 6v6c0 5 3.4 8.4 8 9 4.6-.6 8-4 8-9V6z"/><path d="m9 12 2 2 4-4"/>',
        "grid": '<rect x="3" y="3" width="7" height="7"/><rect x="14" y="3" width="7" height="7"/><rect x="3" y="14" width="7" height="7"/><rect x="14" y="14" width="7" height="7"/>',
    }
    return '<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">%s</svg>' % paths.get(name, "")


def head_html(title, desc, url, og_image, extra_meta="", jsonld=""):
    full_title = title if SITE["name"] in title else "%s | %s" % (title, SITE["name"])
    return """<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%s</title>
<meta name="description" content="%s">
<link rel="canonical" href="%s">
<meta name="author" content="%s">
<meta name="robots" content="index, follow, max-image-preview:large">
<meta property="og:type" content="website">
<meta property="og:site_name" content="%s">
<meta property="og:title" content="%s">
<meta property="og:description" content="%s">
<meta property="og:url" content="%s">
<meta property="og:image" content="%s">
<meta property="og:locale" content="en_US">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:site" content="@%s">
<meta name="twitter:title" content="%s">
<meta name="twitter:description" content="%s">
<meta name="twitter:image" content="%s">
<meta name="theme-color" content="%s">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="alternate" type="application/rss+xml" title="%s RSS" href="/rss.xml">
<link rel="stylesheet" href="/style.css">
%s
%s""" % (
        escape(full_title), escape(desc), escape(url), escape(SITE["author"]),
        escape(SITE["name"]), escape(title), escape(desc), escape(url),
        escape(og_image), escape(SITE["twitter"]), escape(title),
        escape(desc), escape(og_image), escape(SITE["theme"]),
        escape(SITE["name"]), extra_meta,
        ('<script type="application/ld+json">' + jsonld + "</script>") if jsonld else "")


def nav_html(active=""):
    items = []
    for item in NAV:
        cls = ' class="active"' if item["href"] == active else ""
        items.append('<a href="%s"%s>%s<span>%s</span></a>' % (
            item["href"], cls, icon(item.get("icon", "arrow")), escape(item["label"])))
    return "".join(items)


def layout(cfg, active, content, extra_head=""):
    return """<!doctype html>
<html lang="en">
<head>
%s
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="site-head">
  <div class="wrap head-inner">
    <a class="brand" href="/">
      <span class="brand-mark">%s</span>
      <span class="brand-text"><strong>%s</strong><small>%s</small></span>
    </a>
    <nav class="nav" aria-label="Primary">%s</nav>
    <div class="head-actions">
      <button class="icon-btn" id="search-open" aria-label="Search">%s</button>
      <button class="icon-btn" id="theme-toggle" aria-label="Toggle theme">%s</button>
      <a class="btn btn-sm" href="/contact/">Contact</a>
    </div>
  </div>
</header>

<div class="search-panel" id="search-panel" hidden>
  <div class="wrap">
    <div class="search-box">
      <input type="search" id="search-input" placeholder="Search tools, plugins and articles..." autocomplete="off">
      <span class="kbd">ESC</span>
    </div>
    <div id="search-results" class="search-results"></div>
  </div>
</div>

<main id="main">
%s
</main>

<footer class="site-foot">
  <div class="wrap foot-grid">
    <div>
      <a class="brand" href="/">
        <span class="brand-mark">%s</span>
        <span class="brand-text"><strong>%s</strong><small>%s</small></span>
      </a>
      <p class="foot-note">%s</p>
    </div>
    <div class="foot-cols">
      <div>
        <h4>Explore</h4>
        <a href="/tools/">AI Tools</a>
        <a href="/plugins/">Plugins</a>
        <a href="/blog/">Articles</a>
      </div>
      <div>
        <h4>Site</h4>
        <a href="/about/">About</a>
        <a href="/contact/">Contact</a>
        <a href="/privacy/">Privacy</a>
        <a href="/affiliate-disclosure/">Affiliate Disclosure</a>
        <a href="/rss.xml">RSS Feed</a>
      </div>
    </div>
  </div>
  <div class="wrap foot-bottom">
    <span>&copy; %d %s. All rights reserved.</span>
    <span class="foot-disclaimer">Some links are affiliate links &mdash; see <a href="/affiliate-disclosure/">disclosure</a>.</span>
  </div>
</footer>

<script src="/app.js" defer></script>
</body>
</html>""" % (
        head_html(cfg.get("title", SITE["name"]), cfg.get("description", SITE["description"]),
                  cfg.get("url", SITE["url"]), cfg.get("og_image", SITE["og_image"]),
                  cfg.get("extra_meta", ""), cfg.get("jsonld", "")),
        SITE["mark"], escape(SITE["name"]), escape(SITE["tagline"]),
        nav_html(active),
        icon("search"), icon("moon"),
        content,
        SITE["mark"], escape(SITE["name"]), escape(SITE["tagline"]),
        escape(SITE.get("footer_note", "")),
        date.today().year, escape(SITE["name"]))


# ----------------------------------------------------------------------------
# page builders
# ----------------------------------------------------------------------------
def tool_card(meta, slug):
    price = meta.get("pricing", "Free")
    cats = meta.get("categories", []) or ["Tool"]
    cat = cats[0]
    badge = meta.get("badge", "")
    aff = AFF.get(meta.get("affiliate", ""), None) if meta.get("affiliate") else None
    badges = "".join(
        '<span class="badge badge-%s" data-cat="%s">%s</span>' % (
            escape(slugify(c)), escape(titlecase(c)), escape(titlecase(c)))
        for c in cats)
    extra = ('<span class="badge badge-accent">%s</span>' % escape(badge)) if badge else ""
    return """<article class="card tool-card">
  <div class="card-top">
    %s
    %s
  </div>
  <h3><a href="/tools/%s/">%s</a></h3>
  <p>%s</p>
  <div class="card-meta">
    <span class="cat">%s</span>
    <span class="price">%s</span>
  </div>
  <div class="card-actions">
    <a class="btn btn-sm" href="/tools/%s/">Details</a>
    %s
  </div>
</article>""" % (
        badges,
        extra,
        escape(slug), escape(meta.get("title", slug)),
        escape(meta.get("description", "")),
        escape(titlecase(cat)), escape(price),
        escape(slug),
        ('<a class="btn btn-sm btn-ghost" href="%s" target="_blank" rel="nofollow sponsored noopener">Visit</a>' % escape(aff["url"])) if aff else "",
    )


def plugin_card(meta, slug):
    for_ = meta.get("for", "Claude Code")
    cats = meta.get("categories", []) or ["Plugin"]
    cat = cats[0]
    badges = "".join(
        '<span class="badge badge-%s" data-cat="%s">%s</span>' % (
            escape(slugify(c)), escape(titlecase(c)), escape(titlecase(c)))
        for c in cats)
    return """<article class="card tool-card">
  <div class="card-top">
    %s
    <span class="badge badge-for" data-cat="for">%s</span>
  </div>
  <h3><a href="/plugins/%s/">%s</a></h3>
  <p>%s</p>
  <div class="card-meta">
    <span class="cat">%s</span>
    <span class="price">%s</span>
  </div>
  <div class="card-actions">
    <a class="btn btn-sm" href="/plugins/%s/">Details</a>
    <a class="btn btn-sm btn-ghost" href="/plugins/%s/#install">Install</a>
  </div>
</article>""" % (
        badges, escape(for_),
        escape(slug), escape(meta.get("title", slug)),
        escape(meta.get("description", "")),
        escape(titlecase(cat)), escape(meta.get("install", "Install")),
        escape(slug), escape(slug),
    )


def post_card(meta, slug):
    cats = meta.get("categories", []) or ["Article"]
    badges = "".join(
        '<span class="badge badge-%s" data-cat="%s">%s</span>' % (
            escape(slugify(c)), escape(titlecase(c)), escape(titlecase(c)))
        for c in cats)
    return """<article class="card post-card">
  <div class="card-top">
    %s
    %s
  </div>
  <h3><a href="/blog/%s/">%s</a></h3>
  <p>%s</p>
  <div class="card-meta">
    <span class="date">%s</span>
    <span class="clock">%s min read</span>
  </div>
</article>""" % (
        badges,
        ('<span class="badge badge-accent">%s</span>' % escape(meta["badge"])) if meta.get("badge") else "",
        escape(slug), escape(meta.get("title", slug)),
        escape(meta.get("description", excerpt(meta.get("_body", "")))),
        escape(fmt_date(meta.get("date"))), meta.get("_reading", 1),
    )


# ----------------------------------------------------------------------------
# build
# ----------------------------------------------------------------------------
def copy_static():
    if os.path.isdir(STATIC):
        shutil.copytree(STATIC, DIST, dirs_exist_ok=True)


def write(path, content):
    full = os.path.join(DIST, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(content)


def build():
    if os.path.isdir(DIST):
        shutil.rmtree(DIST)
    os.makedirs(DIST, exist_ok=True)
    copy_static()

    posts = read_docs("posts")
    tools = read_docs("tools")
    plugins = read_docs("plugins")
    pages = read_docs("pages")

    for _, m, b in posts:
        m["_body"] = b
        m["_reading"] = reading_time(b)
    posts.sort(key=lambda x: str(x[1].get("date", "")), reverse=True)

    drafts = sum(1 for _, m, _ in posts + tools + plugins if m.get("draft"))
    if drafts:
        print("  skipped %d draft document(s)" % drafts)

    published_posts = [(s, m, b) for s, m, b in posts if not m.get("draft")]
    published_tools = [(s, m, b) for s, m, b in tools if not m.get("draft")]
    published_plugins = [(s, m, b) for s, m, b in plugins if not m.get("draft")]

    # ---- index pages ----
    featured_posts = [p for p in published_posts if p[1].get("featured")][:3]
    featured_tools = [p for p in published_tools if p[1].get("featured")][:6]

    home_cards = "".join(post_card(m, s) for s, m, _ in featured_posts)
    home_tools = "".join(tool_card(m, s) for s, m, _ in featured_tools)
    if not home_tools:
        home_tools = "".join(tool_card(m, s) for s, m, _ in published_tools[:6])

    home = """<section class="hero">
  <div class="wrap hero-inner">
    <div class="hero-copy">
      <span class="pill">%s</span>
      <h1>%s</h1>
      <p class="lede">%s</p>
      <div class="hero-actions">
        <a class="btn" href="/tools/">%s Browse the tools</a>
        <a class="btn btn-ghost" href="/plugins/">%s Browse plugins</a>
      </div>
      <div class="hero-stats">
        <div><strong>%d</strong><span>AI tools</span></div>
        <div><strong>%d</strong><span>Plugins</span></div>
        <div><strong>%d</strong><span>Articles</span></div>
      </div>
    </div>
    <div class="hero-card">
      <div class="hero-card-head">%s What you get</div>
      <ul class="tick-list">
        <li>%s Tested, honest notes &mdash; no copy-paste vendor blurbs</li>
        <li>%s Setup guides that actually work end to end</li>
        <li>%s Open-source and free-first options flagged clearly</li>
        <li>%s Plain-English explanations, no hype</li>
      </ul>
    </div>
  </div>
</section>

<section class="section">
  <div class="wrap">
    <div class="section-head">
      <h2>%s Featured tools</h2>
      <a class="see-all" href="/tools/">See all %s</a>
    </div>
    <div class="grid grid-3">%s</div>
  </div>
</section>

<section class="section section-alt">
  <div class="wrap">
    <div class="section-head">
      <h2>%s Latest articles</h2>
      <a class="see-all" href="/blog/">All articles %s</a>
    </div>
    <div class="grid grid-3">%s</div>
  </div>
</section>

<section class="section">
  <div class="wrap">
    <div class="cta">
      <h2>%s</h2>
      <p>%s</p>
      <form class="subscribe" action="#" method="post" onsubmit="return false;">
        <input type="email" placeholder="you@example.com" aria-label="Email address" required>
        <button class="btn" type="submit">%s Subscribe</button>
      </form>
      <p class="cta-note">%s</p>
    </div>
  </div>
</section>""" % (
        escape(SITE.get("eyebrow", "Personal collection")),
        escape(SITE["hero_title"]),
        escape(SITE["hero_sub"]),
        icon("tools"), icon("plug"),
        len(published_tools), len(published_plugins), len(published_posts),
        icon("star"),
        icon("check"), icon("check"), icon("check"), icon("check"),
        icon("grid"), icon("arrow"), home_tools,
        icon("blog"), icon("arrow"), home_cards,
        escape(SITE.get("cta_title", "Get new tools in your inbox")),
        escape(SITE.get("cta_sub", "")),
        icon("mail"),
        escape(SITE.get("cta_note", "")),
    )

    jsonld_home = json.dumps({
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "WebSite", "@id": SITE["url"].rstrip("/") + "/",
             "url": SITE["url"].rstrip("/") + "/", "name": SITE["name"],
             "description": SITE["description"],
             "inLanguage": "en",
             "potentialAction": {"@type": "SearchAction",
                                 "target": {"@type": "EntryPoint",
                                            "urlTemplate": SITE["url"].rstrip("/") + "/?q={search_term_string}"},
                                 "query-input": "required name=search_term_string"}},
            {"@type": "Person", "@id": SITE["url"].rstrip("/") + "/#author",
             "name": SITE["author"], "url": SITE["url"].rstrip("/") + "/about/"},
            {"@type": "CollectionPage", "@id": SITE["url"].rstrip("/") + "/tools/",
             "name": "AI Tools", "url": SITE["url"].rstrip("/") + "/tools/",
             "isPartOf": {"@id": SITE["url"].rstrip("/") + "/"}},
            {"@type": "CollectionPage", "@id": SITE["url"].rstrip("/") + "/plugins/",
             "name": "Plugins", "url": SITE["url"].rstrip("/") + "/plugins/",
             "isPartOf": {"@id": SITE["url"].rstrip("/") + "/"}},
        ],
    }, indent=2)
    write("index.html", layout({
        "title": SITE["name"],
        "description": SITE["description"],
        "url": SITE["url"].rstrip("/") + "/",
        "og_image": SITE["og_image"],
        "jsonld": jsonld_home,
    }, "/", home))

    # ---- collection pages ----
    def collection_page(title, desc, items, kind, active, base):
        cards = "".join((tool_card(m, s) if kind == "tool" else
                         plugin_card(m, s) if kind == "plugin" else
                         post_card(m, s)) for s, m, _ in items)
        body = """<section class="page-head">
  <div class="wrap">
    <h1>%s</h1>
    <p class="lede">%s</p>
  </div>
</section>
<section class="section">
  <div class="wrap">
    <div class="filter-row" data-filter-root>
      <button class="chip active" data-filter="all">All</button>
    </div>
    <div class="grid grid-3" id="collection-grid">%s</div>
    <p class="empty" id="collection-empty" hidden>Nothing here yet.</p>
  </div>
</section>""" % (escape(title), escape(desc), cards)
        url = SITE["url"].rstrip("/") + "/" + base.strip("/").replace("/index.html", "") + "/"
        item_list = [{
            "@type": "ListItem",
            "position": i + 1,
            "name": m.get("title", s),
            "url": SITE["url"].rstrip("/") + "/" + base.strip("/").replace("/index.html", "") + "/" + s + "/",
        } for i, (s, m, _) in enumerate(items)]
        col_jsonld = json.dumps({
            "@context": "https://schema.org",
            "@graph": [
                {"@type": "CollectionPage", "@id": url, "url": url, "name": title,
                 "description": desc, "inLanguage": "en",
                 "isPartOf": {"@id": SITE["url"].rstrip("/") + "/"},
                 "breadcrumb": {"@type": "BreadcrumbList", "itemListElement": [
                     {"@type": "ListItem", "position": 1, "name": "Home",
                      "item": SITE["url"].rstrip("/") + "/"},
                     {"@type": "ListItem", "position": 2, "name": title, "item": url},
                 ]}},
                {"@type": "ItemList", "name": title, "itemListElement": item_list},
            ],
        }, indent=2)
        write(base, layout({"title": title, "description": desc,
                            "url": url,
                            "og_image": SITE["og_image"],
                            "jsonld": col_jsonld}, active, body))

    collection_page("AI Tools", SITE.get("tools_desc", ""), published_tools, "tool", "/tools/", "tools/index.html")
    collection_page("Plugins", SITE.get("plugins_desc", ""), published_plugins, "plugin", "/plugins/", "plugins/index.html")
    collection_page("Articles", SITE.get("blog_desc", ""), published_posts, "post", "/blog/", "blog/index.html")

    # ---- detail pages ----
    def detail_page(slug, meta, body_md, kind, base):
        html = add_toc(md_to_html(body_md))
        cats = meta.get("categories", [])
        cat = cats[0] if cats else ("Article" if kind == "post" else kind.title())
        aff_key = meta.get("affiliate", "")
        aff = AFF.get(aff_key) if aff_key else None
        related = []
        for s2, m2, _ in (published_posts if kind == "post" else published_tools):
            if s2 != slug and set(m2.get("tags", [])) & set(meta.get("tags", [])):
                related.append((s2, m2))
            if len(related) == 3:
                break
        rel_html = ""
        if related:
            rel_html = ('<section class="section section-alt"><div class="wrap">'
                        '<div class="section-head"><h2>Related</h2></div><div class="grid grid-3">%s</div></div></section>'
                        % "".join(post_card(m, s) if kind == "post" else tool_card(m, s)
                                  for s, m in related))
        aff_block = ""
        if aff:
            aff_block = """<div class="aff-box">
  <div class="aff-box-head">%s Recommended</div>
  <p>%s</p>
  <a class="btn" href="%s" target="_blank" rel="nofollow sponsored noopener">%s %s</a>
  <small>%s</small>
</div>""" % (icon("star"), escape(aff.get("note", "")), escape(aff["url"]),
             icon("external"), escape(aff.get("label", "Open")),
             escape(SITE.get("affiliate_note", "This is an affiliate link.")))
        meta_block = ""
        if kind != "post":
            rows = []
            for label, key in [("Pricing", "pricing"), ("Works with", "for"),
                               ("Category", None), ("License", "license")]:
                if key is None:
                    val = cat
                else:
                    val = meta.get(key)
                if val:
                    rows.append('<div class="spec"><dt>%s</dt><dd>%s</dd></div>' % (escape(label), escape(val)))
            if meta.get("url"):
                rows.append('<div class="spec"><dt>Website</dt><dd><a href="%s" target="_blank" rel="nofollow noopener">%s</a></dd></div>'
                            % (escape(meta["url"]), escape(meta["url"])))
            meta_block = '<dl class="specs">%s</dl>' % "".join(rows)
        art_jsonld = json.dumps({
            "@context": "https://schema.org",
            "@type": "Article" if kind == "post" else "SoftwareApplication",
            "headline": meta.get("title", slug),
            "description": meta.get("description", ""),
            "datePublished": iso_date(meta.get("date")),
            "dateModified": iso_date(meta.get("date") or meta.get("updated")),
            "author": {"@type": "Person", "name": SITE["author"], "url": SITE["url"]},
            "publisher": {"@type": "Person", "name": SITE["author"], "url": SITE["url"]},
            "mainEntityOfPage": {"@type": "WebPage", "@id": SITE["url"].rstrip("/") + base + slug + "/"},
            "image": SITE["og_image"],
            "keywords": ", ".join(meta.get("tags", [])),
            "wordCount": word_count(body_md),
        }, indent=2)
        head_extra = ""
        if kind == "post":
            head_extra = '<meta property="article:published_time" content="%s">' % iso_date(meta.get("date"))
        body_html = """<article class="wrap article">
  <header class="article-head">
    <div class="crumbs"><a href="/">Home</a> <span>/</span> <a href="/%s/">%s</a></div>
    <h1>%s</h1>
    <p class="lede">%s</p>
    <div class="byline">
      <span class="avatar">%s</span>
      <span><strong>%s</strong><small>%s &middot; %s min read</small></span>
    </div>
    <div class="tag-row">%s</div>
  </header>
  %s
  <div class="article-body">
%s
  </div>
  %s
  <div class="article-foot">
    <div class="share">
      <span>Share this</span>
      <a href="https://twitter.com/intent/tweet?url=%s" target="_blank" rel="noopener">X</a>
      <a href="https://www.linkedin.com/sharing/share-offsite/?url=%s" target="_blank" rel="noopener">LinkedIn</a>
      <a href="https://news.ycombinator.com/submitlink?u=%s" target="_blank" rel="noopener">Hacker News</a>
    </div>
    <a class="btn btn-ghost" href="/%s/">%s More %s</a>
  </div>
</article>
%s""" % (
            base.strip("/"), titlecase(cat),
            escape(meta.get("title", slug)),
            escape(meta.get("description", "")),
            SITE["mark"], escape(SITE["author"]),
            escape(fmt_date(meta.get("date"))), meta.get("_reading", reading_time(body_md)),
            "".join('<a class="tag" href="/tag/%s/">%s</a>' % (escape(slugify(t)), escape(t))
                    for t in meta.get("tags", [])),
            meta_block,
            html,
            aff_block,
            escape(SITE["url"].rstrip("/") + "/" + base.strip("/") + "/" + slug + "/"),
            escape(SITE["url"].rstrip("/") + "/" + base.strip("/") + "/" + slug + "/"),
            escape(SITE["url"].rstrip("/") + "/" + base.strip("/") + "/" + slug + "/"),
            base.strip("/"), icon("arrow"), titlecase(cat),
            rel_html,
        )
        url = SITE["url"].rstrip("/") + "/" + base.strip("/") + "/" + slug + "/"
        write(base + slug + "/index.html", layout({
            "title": meta.get("title", slug),
            "description": meta.get("description", ""),
            "url": url,
            "og_image": meta.get("image", SITE["og_image"]),
            "extra_meta": head_extra,
            "jsonld": art_jsonld,
        }, "/" + base.strip("/"), body_html))

    for s, m, b in published_posts:
        detail_page(s, m, b, "post", "blog/")
    for s, m, b in published_tools:
        detail_page(s, m, b, "tool", "tools/")
    for s, m, b in published_plugins:
        detail_page(s, m, b, "plugin", "plugins/")

    # ---- static pages ----
    for s, m, b in pages:
        if m.get("draft"):
            continue
        html = add_toc(md_to_html(b))
        body = """<article class="wrap article article-narrow">
  <header class="article-head">
    <h1>%s</h1>
    %s
  </header>
  <div class="article-body">%s</div>
</article>""" % (escape(m.get("title", s)),
                 ('<p class="lede">%s</p>' % escape(m.get("description", ""))) if m.get("description") else "",
                 html)
        purl = SITE["url"].rstrip("/") + "/" + s + "/"
        page_jsonld = json.dumps({
            "@context": "https://schema.org",
            "@graph": [
                {"@type": "WebPage", "@id": purl, "url": purl,
                 "name": m.get("title", s), "description": m.get("description", ""),
                 "inLanguage": "en",
                 "isPartOf": {"@id": SITE["url"].rstrip("/") + "/"},
                 "breadcrumb": {"@type": "BreadcrumbList", "itemListElement": [
                     {"@type": "ListItem", "position": 1, "name": "Home",
                      "item": SITE["url"].rstrip("/") + "/"},
                     {"@type": "ListItem", "position": 2, "name": m.get("title", s), "item": purl},
                 ]}},
                {"@type": "Person", "@id": SITE["url"].rstrip("/") + "/#author",
                 "name": SITE["author"], "url": SITE["url"].rstrip("/") + "/about/"},
            ],
        }, indent=2)
        write(s + "/index.html", layout({
            "title": m.get("title", s),
            "description": m.get("description", ""),
            "url": purl,
            "og_image": m.get("image", SITE["og_image"]),
            "jsonld": page_jsonld,
        }, "/" + s, body))

    # ---- tag pages ----
    tag_map = {}
    for s, m, b in published_posts + published_tools + published_plugins:
        for t in m.get("tags", []):
            tag_map.setdefault(slugify(t), {"name": t, "items": []})["items"].append((s, m, b))
    for slug, info in tag_map.items():
        cards = "".join(post_card(m, s) for s, m, _ in info["items"])
        body = """<section class="page-head"><div class="wrap">
  <div class="crumbs"><a href="/">Home</a> <span>/</span> <span>Tag</span></div>
  <h1>%s</h1>
  <p class="lede">%d item(s) tagged &ldquo;%s&rdquo;</p>
</div></section>
<section class="section"><div class="wrap"><div class="grid grid-3">%s</div></div></section>""" % (
            escape(info["name"]), len(info["items"]), escape(info["name"]), cards)
        turl = SITE["url"].rstrip("/") + "/tag/%s/" % slug
        tag_jsonld = json.dumps({
            "@context": "https://schema.org",
            "@graph": [
                {"@type": "CollectionPage", "@id": turl, "url": turl,
                 "name": "Tag: %s" % info["name"], "inLanguage": "en",
                 "description": "Articles and tools tagged %s." % info["name"],
                 "isPartOf": {"@id": SITE["url"].rstrip("/") + "/"}},
                {"@type": "ItemList", "name": info["name"], "itemListElement": [
                    {"@type": "ListItem", "position": i + 1, "name": m.get("title", s),
                     "url": SITE["url"].rstrip("/") + "/" + s + "/"}
                    for i, (s, m, _) in enumerate(info["items"])]},
            ],
        }, indent=2)
        write("tag/%s/index.html" % slug, layout({
            "title": "Tag: %s" % info["name"],
            "description": "Articles and tools tagged %s." % info["name"],
            "url": turl,
            "og_image": SITE["og_image"],
            "jsonld": tag_jsonld,
        }, "", body))

    # ---- sitemap ----
    urls = []
    urls.append((SITE["url"].rstrip("/") + "/", "", "1.0"))
    for s, m, _ in published_posts:
        urls.append((SITE["url"].rstrip("/") + "/blog/%s/" % s, iso_date(m.get("date")), "0.8"))
    for s, m, _ in published_tools:
        urls.append((SITE["url"].rstrip("/") + "/tools/%s/" % s, "", "0.7"))
    for s, m, _ in published_plugins:
        urls.append((SITE["url"].rstrip("/") + "/plugins/%s/" % s, "", "0.7"))
    for s, m, _ in pages:
        if not m.get("draft"):
            urls.append((SITE["url"].rstrip("/") + "/" + s + "/", "", "0.5"))
    for slug in tag_map:
        urls.append((SITE["url"].rstrip("/") + "/tag/%s/" % slug, "", "0.3"))

    sm = ['<?xml version="1.0" encoding="UTF-8"?>',
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u, lm, pr in urls:
        sm.append("  <url><loc>%s</loc>%s<priority>%s</priority></url>" % (
            escape(u), ("<lastmod>%s</lastmod>" % lm) if lm else "", pr))
    sm.append("</urlset>")
    write("sitemap.xml", "\n".join(sm))

    # ---- rss ----
    items = []
    for s, m, b in published_posts[:25]:
        link = SITE["url"].rstrip("/") + "/blog/%s/" % s
        items.append("""    <item>
      <title>%s</title>
      <link>%s</link>
      <guid isPermaLink="true">%s</guid>
      <pubDate>%s</pubDate>
      <description>%s</description>
    </item>""" % (escape(m.get("title", s)), escape(link), escape(link),
                  time.strftime("%a, %d %b %Y %H:%M:%S +0000",
                                time.strptime(iso_date(m.get("date")) or "2026-01-01", "%Y-%m-%d")),
                  escape(m.get("description", ""))))
    rss = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">
  <channel>
    <title>%s</title>
    <link>%s</link>
    <description>%s</description>
    <language>en-us</language>
    <lastBuildDate>%s</lastBuildDate>
    <atom:link href="%s/rss.xml" rel="self" type="application/rss+xml"/>
%s
  </channel>
</rss>""" % (escape(SITE["name"]), escape(SITE["url"].rstrip("/") + "/"),
             escape(SITE["description"]),
             time.strftime("%a, %d %b %Y %H:%M:%S +0000", time.gmtime()),
             escape(SITE["url"].rstrip("/")), "\n".join(items))
    write("rss.xml", rss)

    # ---- robots / ads.txt / 404 / search index ----
    write("robots.txt", "User-agent: *\nAllow: /\nDisallow: /search\n\nSitemap: %s/sitemap.xml\n"
          % SITE["url"].rstrip("/"))
    ads = CFG.get("ads", {})
    ads_lines = ["# ads.txt for %s" % SITE["name"]]
    if ads.get("adsense_id"):
        ads_lines.append("google.com, %s, DIRECT, f08c47fec0942fa0" % ads["adsense_id"])
    else:
        ads_lines.append("# Add your AdSense publisher ID after approval, then re-run build.py")
    write("ads.txt", "\n".join(ads_lines) + "\n")

    write("404.html", layout({
        "title": "Page not found",
        "description": "That page does not exist.",
        "url": SITE["url"].rstrip("/") + "/404.html",
        "og_image": SITE["og_image"],
        "jsonld": json.dumps({
            "@context": "https://schema.org",
            "@type": "WebPage",
            "name": "Page not found",
            "url": SITE["url"].rstrip("/") + "/404.html",
            "isPartOf": {"@id": SITE["url"].rstrip("/") + "/"},
        }, indent=2),
    }, "", """<section class="page-head"><div class="wrap">
  <h1>404 &mdash; page not found</h1>
  <p class="lede">That link is broken or the page moved.</p>
  <div class="hero-actions"><a class="btn" href="/">Go home</a>
  <a class="btn btn-ghost" href="/tools/">Browse tools</a></div>
</div></section>"""))

    index_entries = []
    for s, m, b in published_posts:
        index_entries.append({"t": m.get("title", s), "u": "/blog/%s/" % s,
                               "d": m.get("description", excerpt(b)), "k": "Article"})
    for s, m, b in published_tools:
        index_entries.append({"t": m.get("title", s), "u": "/tools/%s/" % s,
                               "d": m.get("description", ""), "k": "Tool"})
    for s, m, b in published_plugins:
        index_entries.append({"t": m.get("title", s), "u": "/plugins/%s/" % s,
                               "d": m.get("description", ""), "k": "Plugin"})
    write("search-index.json", json.dumps(index_entries, ensure_ascii=False))

    print("  %d pages, %d tools, %d plugins, %d articles, %d tags"
          % (len(pages), len(published_tools), len(published_plugins),
             len(published_posts), len(tag_map)))
    print("  output: %s" % DIST)


if __name__ == "__main__":
    print("Building %s ..." % CFG["site"]["name"])
    build()
    print("Done.")
