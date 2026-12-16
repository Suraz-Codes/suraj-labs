---
title: "Obsidian"
description: "A local-first Markdown knowledge base with a huge plugin ecosystem. The notes app I actually keep everything in — private, portable, and yours forever."
date: 2026-09-28
categories: ["Productivity"]
pricing: "Free for personal use"
license: "Proprietary (free for personal use)"
for: "Windows, macOS, Linux, iOS, Android"
url: "https://obsidian.md"
affiliate: ""
tags: ["notes", "markdown", "knowledge-base", "local-first", "productivity"]
featured: true
---

Obsidian is a Markdown editor where your notes live as plain `.md` files in a folder on your disk. No proprietary database, no account required, no sync lock-in. You can delete Obsidian tomorrow and still open every note in Notepad.

## Why local-first matters

- Your notes are files, so you can grep them, script them, back them up with the tools you already use, and put them in Git
- Works fully offline
- No subscription needed for local use
- The entire vault is portable — move it to another machine and everything works

## The plugin ecosystem is the point

Obsidian's core is deliberately small. The power comes from community plugins, and there are thousands.

| Plugin | What it does | Why it matters |
|---|---|---|
| **Dataview** | Query your notes like a database | Treat tags and frontmatter as a table, then filter and display live |
| **Templater** | Scriptable templates | Auto-fill dates, prompts, boilerplate on new note creation |
| **Tasks** | Todo management inside notes | Recurring tasks with due dates, no separate app |
| **Obsidian Git** | Version control for your vault | Every change committed — sync conflicts solved, history preserved |
| **QuickAdd** | Capture anything fast | One hotkey to file a thought into the right note |
| **Excalidraw** | Whiteboard inside your vault | Diagrams that live next to the notes they explain |

## A folder structure that scales

```text
vault/
  00-inbox/        # everything lands here first
  10-projects/     # active work
  20-areas/        # ongoing responsibilities
  30-resources/    # reference material
  40-archive/      # done
  attachments/     # images, PDFs
```

Capture into inbox, process weekly. This is the only organisational habit that matters — the rest is preference.

## Frontmatter makes it queryable

Every note can carry metadata:

```yaml
---
type: project
status: active
tags: [ai-tools, q1-2027]
created: 2026-12-08
---
```

Combined with Dataview, you get a dashboard of every active project, every note tagged `ai-tools`, everything created this month — no manual tracking.

## The honest gripes

- **Plugins can conflict.** A bad plugin after a major update is a real risk. Back up before updating
- **Mobile is weaker.** The mobile app works but it's clearly the desktop app that matters
- **Sync is a paid add-on.** You can use [[aff:cloudflare]] R2, Git, or iCloud/OneDrive/Dropbox instead — I've used the Git route, it works well
- **Learning curve on plugin discovery.** There's no curated "best of" — which is exactly why sites like this exist

## Verdict

The best note-taking setup for anyone who wants their data to stay theirs. Free for personal use, and the plugin ecosystem is unmatched.

## Where to go next

- [Notion](/tools/notion/) — better for sharing and real-time collaboration
- [Obsidian plugins](/plugins/) — the specific plugins I actually use
