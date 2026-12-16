---
title: "Claude Code"
description: "Anthropic's terminal-first coding agent. The tool that changed how I actually write code — plan, edit, test, commit, all from one prompt."
date: 2026-11-20
categories: ["Coding Agent"]
pricing: "Free tier + paid plans"
license: "Proprietary"
for: "Terminal"
url: "https://claude.ai/code"
affiliate: ""
tags: ["coding-agent", "terminal", "automation", "anthropic", "productivity"]
featured: true
---

Claude Code runs in your terminal and writes real code in your actual project. Not a chat window that gives you snippets to paste — it reads your repo, edits files, runs commands, and fixes its own mistakes.

## Why I keep coming back to it

Most AI coding tools are autocomplete with extra steps. Claude Code is different: it operates on the whole codebase at once.

- **Reads before it writes.** It maps your project structure and existing conventions before touching anything, so the code it adds looks like it belongs there
- **Runs the tests.** If a test fails after a change, it reads the failure and fixes it. This is the single biggest quality difference
- **Handles the boring parts.** Renaming a symbol across 40 files, writing a migration, updating a config in 12 places — that's where it saves hours, not minutes
- **Git-aware.** It commits in logical chunks with readable messages

## Getting started

Install the CLI, then run it inside any project:

```bash
npm install -g @anthropic-ai/claude-code
cd your-project
claude
```

On first run it walks you through authentication. From there:

```bash
claude                    # interactive session
claude "add tests for the auth module"
claude -p "explain what this repo does"   # one-shot, prints result
```

### The slash commands worth knowing

| Command | What it does |
|---|---|
| `/init` | Scans the repo and writes a `CLAUDE.md` so future sessions start with context |
| `/plan` | Plans the change before touching code — review it, then approve |
| `/review` | Reviews the current diff for bugs and security issues |
| `/compact` | Summarises the conversation to keep long sessions going |

## The one habit that matters

Run `/init` once per project. It creates a `CLAUDE.md` file capturing your stack, conventions and gotchas. Every future session reads it automatically, so the agent stops asking basic questions and starts matching your style.

This single file is the difference between a tool that fights your codebase and one that extends it.

## Where it struggles

- **Long-running background work.** It works best in tight loops where it can see the result of each step
- **Very large codebases.** It needs good `CLAUDE.md` context; without it, it wanders
- **Unsaved editor state.** It reads files from disk, so commit or save before asking it to work

## Verdict

If you write code in any form, this is the highest-leverage AI tool currently available. The free tier is enough to evaluate it properly.

## Where to go next

- [Cursor](/tools/cursor/) — a full editor built around AI, better if you want autocomplete-plus-agent in one IDE
- [Continue](/tools/continue/) — open-source alternative for VS Code
