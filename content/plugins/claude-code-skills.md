---
title: "Claude Code Skills"
description: "Reusable instruction packs that turn Claude Code from a generalist into a specialist for your codebase. The plugin system that quietly removes repetition from every session."
date: 2026-11-22
categories: ["Agent"]
pricing: "Free, open source"
install: "Copy to .claude/skills/"
for: "Claude Code"
url: "https://docs.claude.com/en/docs/claude-code/skills"
tags: ["claude-code", "agent", "skills", "automation", "workflow"]
featured: true
---

A Claude Code skill is a folder of instructions that Claude loads when the task calls for it. Instead of re-explaining your conventions every session, you package them once and Claude applies them automatically.

## How skills work

A skill is a directory with a `SKILL.md`:

```text
.claude/skills/
  pdf-processing/
    SKILL.md
    scripts/
      extract.py
    references/
      field-mapping.md
```

The frontmatter tells Claude when to load it:

```markdown
---
name: pdf-processing
description: Extract structured data from PDF invoices and receipts. Use when working with invoice PDFs, receipts, or billing documents.
---

# PDF Invoice Processing

## When to use
Any task involving extracting fields from invoice or receipt PDFs.

## Steps
1. Read `references/field-mapping.md` for the required fields
2. Run `scripts/extract.py <pdf-path>` to pull the text layer
3. For scanned PDFs, OCR first — do not attempt text extraction on image-only pages
4. Validate extracted totals against the stated subtotal and tax

## Pitfalls
- Never guess a field. Leave it null and report it missing
- Currency codes must be preserved exactly as printed
```

Claude reads the `description` to decide relevance, and loads the full body only when it matches. That keeps the context window clean.

## Why this is better than a CLAUDE.md

`CLAUDE.md` is always loaded — every session, every request. That's fine for a handful of rules and wasteful for a hundred.

A skill is **loaded on demand**. Ten specialised skills cost you nothing until the matching one fires. That's the difference between a context file and a knowledge base.

## The skills that save me the most time

| Skill | What it handles |
|---|---|
| **Test runner** | Knows your test command, how to run one file, how to read failure output |
| **Lint & format** | Your exact lint invocation and the auto-fix command |
| **Database migrations** | Your migration tool, naming convention, and the rule about never editing an applied migration |
| **API endpoint conventions** | Route naming, auth middleware, validation pattern, response shape |
| **Release checklist** | Version bump, changelog, tag, publish steps |
| **Incident response** | Logs to pull, services to check, escalation path |

Each one removes a chunk of back-and-forth from every session that touches that area.

## Writing one that works

**The description is the trigger.** Be specific about *when* it applies, not just what it is. "Use when working with invoice PDFs" beats "PDF helper".

**Put the gotchas in it.** The most valuable content isn't the happy path — it's "never edit an applied migration" and "OCR scanned pages first". Those are the mistakes that cost real time.

**Keep the body short.** Long skills get skimmed. Link to reference files for the detail.

**Scripts over prose.** If the procedure is deterministic, write a script Claude runs rather than instructions it follows. Fewer mistakes.

## Personal skills vs project skills

- **Project skills** — `.claude/skills/` in the repo, committed, shared with the team
- **Personal skills** — `~/.claude/skills/`, available across all your projects

I keep project conventions in the repo and my personal workflow preferences in the user directory.

## The honest gripes

- **Skill quality varies wildly.** A vague skill makes Claude slower, not faster. Bad skills are worse than none
- **Description tuning takes iteration.** If it fires at the wrong time, rewrite the description, not the body
- **Not portable across clients.** Skills are a Claude Code convention; MCP is the portable standard

## Verdict

The highest-leverage configuration work you can do for an agent — and it's basically free. If you find yourself explaining the same thing twice, that's a skill.

## Where to go next

- [Claude Code](/tools/claude-code/) — the client these run in
- [MCP server](/plugins/mcp-server/) — the portable way to add external tools
