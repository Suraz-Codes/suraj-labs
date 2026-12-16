---
title: "Cursor"
description: "The VS Code fork with AI woven through the editor instead of bolted on. Best-in-class inline editing and a genuinely useful agent mode."
date: 2026-10-12
categories: ["Coding Agent"]
pricing: "Free tier + $20/mo Pro"
license: "Proprietary"
for: "VS Code, macOS, Windows, Linux"
url: "https://cursor.com"
affiliate: "cursor"
tags: ["coding-agent", "ide", "vscode", "autocomplete", "productivity"]
featured: true
---

Cursor takes VS Code, adds a deeply integrated AI layer, and gets the details right in a way most AI editors don't. If you want AI inside your editor rather than a terminal alongside it, this is the one to try.

## What makes it different from VS Code + Copilot

- **Tab completion that predicts multi-line edits**, not just the next token. It infers "if I'm writing this function, I'll also need this import" and inserts it
- **Composer mode** — describe a change in plain English, it edits across multiple files at once
- **Context awareness** — `@Codebase` pulls in your whole repo; `@Web` pulls live docs; `@Docs` scopes to a specific library
- **Instruct mode** — select code, describe the change, get a diff you accept or reject per hunk

## The setup that makes it good

Cursor's default context window can feel shallow on large projects. Two things fix it:

```json
// .cursor/rules/project-rules.mdc
---
description: Project conventions
alwaysApply: true
---

- Use TypeScript strict mode
- Prefer named exports over default exports
- All API routes live in src/app/api/
- Never use console.log — use the logger in src/lib/logger.ts
```

**Always-on rules** get injected into every request. Write your stack, folder layout and conventions there once, and the AI stops guessing.

## Composer vs. agent mode

- **Composer** — you're co-piloting. It proposes edits, you steer
- **Agent** — it gets a task and works through it, running commands and reading files. Slower, but closer to Claude Code's model

For quick changes, Composer. For multi-file refactors, Agent.

## The honest gripes

- **It's VS Code underneath**, so it inherits VS Code's extension ecosystem and its occasional rough edges
- **Resource usage is noticeably higher** than plain VS Code on big projects
- **Pricing adds up.** The $20/month Pro tier is the realistic one; the free tier limits agent usage heavily
- **Privacy.** Check their data retention settings if you work on client code — default behaviour has changed over time

## Verdict

The best choice if you want AI *inside* an IDE and prefer autocomplete-heavy workflows. Pair it with [[aff:hostinger]] or any host and you're fully set up.

## Where to go next

- [Claude Code](/tools/claude-code/) — stronger agent, lives in the terminal
- [Continue](/tools/continue/) — open source, keeps VS Code stock
