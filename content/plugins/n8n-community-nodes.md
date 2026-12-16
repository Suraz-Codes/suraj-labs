---
title: "n8n Community Nodes"
description: "The community node packages that extend n8n with AI, databases and messaging. The specific ones I install on every new n8n instance."
date: 2026-11-08
categories: ["Automation"]
pricing: "Free, open source"
install: "Community nodes UI"
for: "n8n"
url: "https://docs.n8n.io/integrations/creating-nodes/"
tags: ["n8n", "automation", "workflow", "nodes", "ai"]
---

n8n's built-in nodes cover the mainstream apps. The community nodes cover everything else — and a few of them are the reason n8n is worth self-hosting.

## Installing them

n8n blocks community node installs by default for security reasons. Enable them once:

```bash
export N8N_COMMUNITY_PACKAGES_ENABLED=true
```

Or set it in your `docker-compose.yml`:

```yaml
environment:
  - N8N_COMMUNITY_PACKAGES_ENABLED=true
  - N8N_ENCRYPTION_KEY=your-long-random-key
```

Then in the n8n UI: **Settings → Community nodes → Install**. Restart n8n afterwards.

## The nodes I actually install

| Node | What it adds | Why |
|---|---|---|
| **@n8n/n8n-nodes-langchain** | The whole LangChain ecosystem — OpenAI, Anthropic, vector stores, agents, chains | The single biggest addition. Turns n8n into an AI workflow platform |
| **n8n-nodes-mcp** | MCP client and server nodes | Expose workflows as tools to agents, and let agents call workflows |
| **n8n-nodes-openai** | OpenAI node | Assistants API, image generation, embeddings, fine-tuning |
| **n8n-nodes-ollama** | Local model node | Run workflows against a local model via Ollama — no API cost, no data leaving |
| **n8n-nodes-postgresql** | Postgres node | Real database instead of SQLite for self-hosted setups |
| **n8n-nodes-supabase** | Supabase node | Auth, Postgres, storage, edge functions in one node |
| **n8n-nodes-telegram** | Telegram node | Send messages and files — handy for personal alerts |
| **n8n-nodes-notion** | Notion node | Full API coverage for databases and pages |
| **n8n-nodes-http-request-auth** | OAuth2 helpers | Auth flows that the built-in node doesn't cover |

## The LangChain node is the important one

`@n8n/n8n-nodes-langchain` gives you LLM chains, agents, retrieval-augmented generation, output parsers and a dozen vector-store connectors. That's what turns n8n from "connect two APIs" into "build a pipeline that reasons".

A RAG workflow looks like this:

```
Trigger → Document Loader → Text Splitter → Vector Store (embed)
   → Vector Store Retriever → Chat Model → Output Parser → Respond
```

The vector-store node supports Pinecone, Qdrant, Weaviate, pgvector, Supabase and more — so your retrieval can live wherever you want.

## The MCP node is the new one

`n8n-nodes-mcp` is the bridge between your workflows and AI agents. Two directions:

- **MCP Client node** — your workflow calls any MCP server's tools. Add a web-search or filesystem tool to a workflow without writing an integration
- **MCP Server Trigger** — expose a workflow as an MCP tool. Claude Code or any other agent can then invoke your workflow as if it were a native tool

That last one is the interesting bit: you build a "publish article to my site" workflow once, expose it over MCP, and every agent you use can call it.

## The Ollama node keeps costs at zero

Point it at `http://localhost:11434` and the whole workflow runs on your machine. For classification, extraction, summarising and routing — the bulk of practical automation — a local 7B model handles it fine and costs nothing.

## The honest gripes

- **Node quality varies.** Some community nodes are abandoned or have breaking bugs. Check the last update date before relying on one
- **Installing them is a security decision.** Community nodes run arbitrary code in your n8n container. Only install from the official community registry
- **Version conflicts are real.** A node built for n8n 0.x may break on 1.x. Check the compatibility range
- **Debugging is harder.** When a community node misbehaves, the stack trace is less documented than built-in nodes

## Verdict

Install the LangChain node and the MCP node on day one, then add others as you need them. Those two cover the majority of the extra capability.

## Where to go next

- [n8n](/tools/n8n/) — the platform itself
- [MCP server](/plugins/mcp-server/) — the protocol these nodes speak
- [Ollama](/tools/ollama/) — free local inference for your workflows
