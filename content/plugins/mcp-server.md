---
title: "MCP Server"
description: "The Model Context Protocol server that gives any AI agent access to your files, git, databases and APIs. The plumbing behind most serious agent setups."
date: 2026-11-22
categories: ["Agent"]
pricing: "Free, open source"
install: "npx / pip install"
for: "Claude Code, Cursor, Continue, any MCP client"
url: "https://modelcontextprotocol.io"
tags: ["mcp", "agent", "integration", "automation", "tools"]
---

MCP (Model Context Protocol) is an open standard for connecting AI agents to external tools and data. An MCP server exposes capabilities — read a file, query a database, call an API, search the web — and any MCP-compatible client can use them.

This is the single most important plugin category right now. It's the difference between an agent that can only talk and one that can *do*.

## How it works

```
┌────────────┐      MCP JSON-RPC over stdio/HTTP      ┌──────────────┐
│ AI client  │ ──────────────────────────────────────► │ MCP server   │
│ (Claude    │ ◄────────────────────────────────────── │ (filesystem, │
│  Code, etc)│      tools, resources, prompts         │  git, db...) │
└────────────┘                                        └──────────────┘
```

The server advertises **tools** (functions the model can call), **resources** (data it can read) and **prompts** (reusable templates). The client decides which to expose to the model.

## The servers worth installing

| Server | What it gives the agent | Install |
|---|---|---|
| **filesystem** | Read/write/search files in scoped directories | `npx @modelcontextprotocol/server-filesystem` |
| **git** | Commit, diff, branch, inspect history | `uvx mcp-server-git` |
| **postgres** / **sqlite** | Run queries against your database | `npx @modelcontextprotocol/server-postgres` |
| **fetch** | Fetch and convert a web page to markdown | `uvx mcp-server-fetch` |
| **puppeteer** | Drive a real browser, take screenshots | `npx @modelcontextprotocol/server-puppeteer` |
| **brave-search** / **perplexity** | Web search with real results | `npx @modelcontextprotocol/server-brave-search` |
| **slack** | Read and post messages | `npx @modelcontextprotocol/server-slack` |
| **memory** | Persistent knowledge store across sessions | `npx @modelcontextprotocol/server-memory` |

## Installing into Claude Code

Add the server to your project config:

```bash
claude mcp add filesystem -- npx @modelcontextprotocol/server-filesystem "C:/Users/you/projects"
claude mcp add fetch -- uvx mcp-server-fetch
claude mcp list
```

Then verify it's connected:

```bash
claude mcp list
# Shows each server and its status
```

Or put it in `.mcp.json` so the whole team gets it:

```json
{
  "mcpServers": {
    "filesystem": {
      "command": "npx",
      "args": ["@modelcontextprotocol/server-filesystem", "C:/Users/you/projects"]
    },
    "fetch": {
      "command": "uvx",
      "args": ["mcp-server-fetch"]
    }
  }
}
```

## The one you should set up first

The **filesystem server**, scoped to a single project directory. It turns Claude Code from "suggests code you paste" into "edits your project", and the scope keeps it from wandering into your whole disk.

## Security notes that actually matter

MCP servers run with your user's permissions. Treat installing one the same as installing a package.

- **Scope filesystem servers tightly.** Never point one at your home directory
- **Review the server source.** Prefer well-known, actively maintained servers
- **Watch for prompt injection.** An MCP server that fetches arbitrary URLs can feed the model hostile instructions. Treat fetched content as untrusted data, not commands
- **Don't expose database servers to the public internet.** If you need remote access, put it behind authentication and a tunnel
- **Pin versions** in your config so an update doesn't silently change behaviour

## Verdict

If you're running agents seriously, MCP is not optional. It's the integration layer, and it works across every major client.

## Where to go next

- [Claude Code](/tools/claude-code/) — the client I use most with these
- [n8n](/tools/n8n/) — expose your workflows to agents over MCP
