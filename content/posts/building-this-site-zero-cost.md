---
title: "Building This Site: Zero Cost, Zero Dependencies"
description: "How a personal AI tools site runs on nothing but a free domain, a free static host and Python's standard library — no npm, no framework, no build pipeline."
date: 2026-12-08
categories: ["Guides"]
featured: false
tags: ["static-site", "python", "cloudflare", "hosting", "tutorial"]
---

This site is running on a stack that costs nothing and needs nothing installed. No Node, no npm packages, no framework, no build toolchain. Just Python 3 and a text editor.

Here's the whole architecture.

## The stack

| Layer | Choice | Cost |
|---|---|---|
| Domain | `.com.np` custom domain | Already owned |
| Hosting | Cloudflare Pages (static) | Free, unlimited bandwidth |
| SSL + CDN + DNS | Cloudflare | Free |
| Generator | Python 3 standard library | Free |
| Search | Client-side JSON index | Free |
| Analytics | Cloudflare Web Analytics | Free, no cookies |

## Why a custom generator instead of Astro or Hugo

Static site generators exist because most people don't want to write one. But they add a dependency tree, a Node install, and a build step before you can publish a single page.

For a content site, the requirements are narrow:

- Read Markdown files
- Convert them to HTML
- Apply a template
- Write the result to a folder

That's a few hundred lines of Python with nothing but the standard library. No `npm install`, no version conflicts, no "works on my machine" build failures.

**The build takes under a second.** You edit a file, run `python build.py`, upload the folder.

## The directory structure

```text
site/
  build.py             # the whole generator
  site.config.json     # site name, nav, affiliate links
  content/
    posts/             # blog articles
    tools/             # tool reviews
    plugins/           # plugin & integration notes
    pages/             # about, contact, privacy...
  static/
    style.css
    app.js
    favicon.svg
  dist/                # generated output — this is what you upload
```

## Front matter, YAML-lite

Each document starts with a simple header:

```markdown
---
title: "Claude Code"
description: "Anthropic's terminal-first coding agent."
date: 2026-11-20
categories: ["Coding Agent"]
pricing: "Free tier + paid plans"
tags: ["coding-agent", "terminal"]
featured: true
---

The article body starts here.
```

A tiny parser handles it — key-value pairs, quoted strings, inline lists, booleans. No YAML library needed because the format is narrow.

## Draft handling

`draft: true` excludes a document from output, the sitemap and the RSS feed. Write freely, publish deliberately.

That matters more than it sounds. An unlisted draft is still a liability — if it gets indexed it's out there forever.

## The build

```bash
python build.py
```

It does everything:

1. Read every Markdown file in `content/`
2. Parse front matter, skip drafts
3. Convert Markdown to HTML
4. Render each page through the layout template
5. Generate collection pages, tag pages, search index
6. Write `sitemap.xml`, `rss.xml`, `robots.txt`, `ads.txt`, `404.html`
7. Copy `static/` into the output

## Deployment: drag and drop

Cloudflare Pages accepts a folder upload directly:

1. Log in to the Cloudflare dashboard → **Workers & Pages**
2. **Create** → **Pages** → **Upload assets**
3. Drag the `dist/` folder in

That's it. The site is live in seconds.

For ongoing updates, connect a Git repository instead and every push auto-deploys.

## Custom domain + SSL

Once the project is live:

1. **Pages → your project → Custom domains** → add `surajchaudhary.com.np`
2. Cloudflare automatically creates the DNS record
3. SSL certificate issues within a minute

## What this buys you

- **Zero hosting cost** — no server, no database, nothing to patch
- **No dependency rot** — Python 3.8+ and nothing else
- **Fast** — static files on a 300-city CDN
- **Secure** — no server-side code means no server-side vulnerabilities
- **Portable** — the whole site is text files in a folder

## The trade-off

Writing markdown by hand instead of using a WYSIWYG editor. If that bothers you, [Notion](/tools/notion/) exports to Markdown, and Obsidian writes Markdown natively — so you can author anywhere and still publish here.

## Where to go next

- [The tools](/tools/) — what this site actually catalogs
- [Local-first AI workflow](/plugins/local-first-ai-stack/) — running models yourself
