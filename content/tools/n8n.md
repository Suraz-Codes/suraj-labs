---
title: "n8n"
description: "Open-source workflow automation you can self-host. The visual builder for wiring APIs together without writing glue code — and self-hosting it is free forever."
date: 2026-11-05
categories: ["Automation"]
pricing: "Free self-hosted (€20/mo cloud)"
license: "Sustainable Use License (fair-code)"
for: "Docker, npm, self-hosted"
url: "https://n8n.io"
affiliate: ""
tags: ["automation", "workflow", "api", "integration", "self-hosted", "no-code"]
featured: true
---

n8n is workflow automation with a visual editor. Connect apps as nodes, wire them together, and it runs the pipeline on a schedule or on a webhook trigger. The open-source version is free to self-host indefinitely.

## Why self-host it

The cloud version is €20/month for the starter plan. Self-hosting costs you a small server and gives you:

- **Unlimited workflows** (community edition)
- **No per-execution fee** beyond your server
- **Your data never leaves your server** — important if you're handling anything sensitive
- **Community nodes** — self-hosted installs can install any community node; cloud is restricted

If you have a $5–10/month VPS, it pays for itself immediately at any real usage volume. [[aff:hostinger]] has cheap VPS plans if you need one.

## Getting it running

The Docker route is the cleanest:

```bash
docker run -it --rm --name n8n \
  -p 5678:5678 \
  -e N8N_ENCRYPTION_KEY="change-this-to-a-long-random-string" \
  -e N8N_BASIC_AUTH_ACTIVE=true \
  -e N8N_BASIC_AUTH_USER=you@example.com \
  -e N8N_BASIC_AUTH_PASSWORD="a-strong-password" \
  -v n8n_data:/home/node/.n8n \
  n8nio/n8n
```

That encryption key matters — it encrypts credentials stored in the database. Lose it and you lose access to every saved credential. Store it in a password manager.

## The workflows I actually run

| Workflow | What it does | Trigger |
|---|---|---|
| **Content pipeline** | New post in Notion → generate OG image → publish to WordPress → schedule social | Database entry |
| **Weekly digest** | Collect RSS items → summarise with AI → send to email | Schedule |
| **Lead capture** | Form submission → add to CRM → send Telegram notification | Webhook |
| **Backup job** | Dump database → encrypt → push to S3 | Cron |

## The node library

n8n ships with hundreds of built-in integrations — Google Sheets, Slack, Postgres, Stripe, Telegram, and most of them are just "make an authenticated HTTP request" with the auth handled.

Community nodes extend it further: **OpenAI**, **Anthropic**, **Supabase**, **Vector Store for RAG**, **MCP Server**, and many more. Install them from the community node list in the UI.

## The honest gripes

- **Self-hosting is real work.** Backups, updates, TLS, monitoring. Not "set and forget" unless you automate it
- **The visual builder gets messy.** Complex workflows with 30+ nodes are painful to maintain. Split into sub-workflows
- **License is fair-code, not open source.** Free for internal and personal use; if you resell it as a service, you need a paid license
- **Error handling is manual.** A workflow that fails at 3am needs alerting set up separately — build that in from the start

## Verdict

The best free automation platform if you're comfortable running a container. Pair it with [[aff:cloudflare]] for DNS and HTTPS and you've got a solid stack for the price of a coffee.

## Where to go next

- [MCP servers](/plugins/mcp-server/) — let Claude Code and other agents call your n8n workflows
- [PostgreSQL](/tools/postgresql/) — a proper database instead of SQLite for self-hosted n8n
