---
title: "Continue"
description: "Open-source AI coding assistant for VS Code and JetBrains. Bring your own API key, choose any model, keep your code on your machine — the anti-Copilot alternative."
date: 2026-09-15
categories: ["Coding Agent"]
pricing: "Free, open source"
license: "Apache 2.0"
for: "VS Code, JetBrains"
url: "https://continue.dev"
affiliate: ""
tags: ["coding-agent", "open-source", "vscode", "ollama", "privacy"]
featured: false
---

Continue is an open-source AI assistant that lives in VS Code and JetBrains. It's the opposite of Copilot in one specific way that matters: **you bring your own model.** Any API, or a local Ollama model, or a self-hosted endpoint — your code never goes anywhere you didn't choose.

## Why it exists

Copilot is convenient but it's a closed product with a subscription, a fixed model list, and telemetry you can't fully configure. Continue's answer: same UX, but the model layer is yours.

- **Use any provider** — OpenAI, Anthropic, Google, Mistral, Groq, OpenRouter, Azure
- **Use a local model** — point it at Ollama or llama.cpp and nothing leaves your machine
- **Configure it in YAML** — the whole assistant setup is a file in your repo, committed alongside the code
- **Apache 2.0** — free, open, self-host the whole thing if you want

## Configuration

Create `~/.continue/config.yaml`:

```yaml
name: Local Assistant
version: 1.0.0
schema: v1

models:
  - name: Qwen3 8B (local)
    provider: ollama
    model: qwen3:8b
    apiBase: http://localhost:11434

  - name: Claude
    provider: anthropic
    model: claude-sonnet-4-5
    apiKey: $ANTHROPIC_API_KEY

context:
  - provider: file
  - provider: codebase
  - provider: terminal
```

Then add a rule file the assistant always reads:

```yaml
# .continue/rules.md
- Use TypeScript strict mode
- Prefer named exports
- Tests live in __tests__/ and use Vitest
```

## The feature that sells it

**Tab autocomplete with local models.** For a lot of people this alone justifies the switch. With Ollama running `qwen3:8b` and Continue pointing at it, you get completion with zero API cost and zero data leaving the machine.

## The honest gripes

- **You maintain the config.** Provider changes, model name changes, schema updates — you're the one fixing it
- **Extension quality lags Copilot.** It's good, not great. Some flows feel a step behind
- **Setup friction is real.** Compared with "sign in and start", this is a real afternoon
- **Local model quality** is the ceiling — a 7B local model completes worse than a frontier hosted one

## Verdict

The right choice if you want AI assistance without vendor lock-in or sending code to a third party. Overkill if you just want autocomplete that always works.

## Where to go next

- [Ollama](/tools/ollama/) — the local model backend for this
- [Cursor](/tools/cursor/) — a smoother all-in-one if you don't mind a closed product
