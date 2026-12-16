# Suraj Labs

A personal collection of AI tools, plugins and workflows worth your time.

**Live site:** https://www.surajchaudhary.com.np

## What this is

A static site about AI tooling — tool reviews, plugin and integration notes, and
guides on workflows that actually work. Every entry states who it's for, how to
start, what the catch is, and what to use it alongside.

## How it's built

No framework, no dependencies, no build tooling to install. A Python 3
standard-library generator turns Markdown into HTML.

```text
build.py             generator (stdlib only)
og_image.py          1200x630 PNG + TrueType renderer for the social card
validate.py          structural checker - run after every build
perf.py              page-weight and request-count report
site.config.json     site name, navigation, affiliate links
content/
  posts/             blog articles
  tools/             tool reviews
  plugins/           plugin and integration notes
  pages/             about, contact, privacy, disclosure, disclaimer
static/              stylesheet, javascript, favicon, OG image
dist/                build output - this is what gets deployed
```

## Writing a post

Create a Markdown file in the right `content/` folder with front matter:

```markdown
---
title: "Your Title"
description: "One sentence for the card and the search index."
date: 2026-12-08
categories: ["Guides"]
tags: ["example", "howto"]
featured: false
---

Body content in Markdown. Code fences, tables, lists and images all work.
```

Set `draft: true` to keep something unpublished - it is excluded from the
output, the sitemap and the RSS feed.

## Building

```bash
python build.py        # regenerates dist/
python validate.py     # must print "PROBLEMS: 0" before deploying
python perf.py         # optional: page weight and SEO readiness report
```

The build takes about one second.

## Deploying

The site is deployed to Cloudflare Pages. Cloudflare watches the repository and
rebuilds automatically on every push to `main`, using:

- **Build command:** `python3 build.py`
- **Output directory:** `dist`

To publish a change:

```bash
python build.py && git add -A && git commit -m "your message" && git push
```

## Content policy

Reviews are honest. Tools are listed because they are useful, not because they
pay a commission. Affiliate links are disclosed on every page that contains one.

## License

Content and code in this repository are the author's own. Third-party tool names
are used for identification only.
