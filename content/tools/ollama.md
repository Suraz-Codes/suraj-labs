---
title: "Ollama"
description: "Run Llama, Qwen, Mistral and other open models on your own machine. Free, private, no API bill — the easiest way to get a local LLM working today."
date: 2026-10-30
categories: ["AI Model"]
pricing: "Free, open source"
license: "MIT"
for: "Windows, macOS, Linux"
url: "https://ollama.com"
affiliate: ""
tags: ["llm", "local-ai", "open-source", "privacy", "models"]
featured: true
---

Ollama downloads and runs open-weight models on your own hardware with one command. No API key, no per-token cost, no data leaving your machine.

## Why run models locally

- **Cost.** A local model costs electricity. A hosted API costs per token, forever
- **Privacy.** Prompts never leave your machine. If you're working with client code, credentials or unreleased ideas, that matters
- **Availability.** No rate limits, no outages, no quota
- **Offline.** Works on a plane

The trade-off is quality: the best local model today is roughly on par with a hosted model from a year ago. For many tasks that's plenty.

## Getting started

Install from [ollama.com](https://ollama.com), then:

```bash
ollama pull qwen3:8b
ollama run qwen3:8b
```

That's it. The model downloads, loads, and you're chatting.

## Model sizes and what to pick

| Model | VRAM / RAM needed | Good for |
|---|---|---|
| `qwen3:0.6b` | ~2 GB | Testing, trivial tasks |
| `qwen3:4b` | ~6 GB | Chatting on a laptop |
| `qwen3:8b` | ~12 GB | Coding help, summarising |
| `qwen3:14b` | ~20 GB | Quality work on a decent GPU |
| `qwen3:32b` | ~28 GB | Near-frontier quality, needs a serious GPU |
| `llama3.2:3b` | ~5 GB | Fast general use |
| `mistral:7b` | ~10 GB | Strong reasoning for its size |
| `codellama:13b` | ~20 GB | Code-specific tasks |

**Rule of thumb:** for a 16 GB laptop, 8B models are the sweet spot. For 32 GB of RAM without a GPU, 14B works but slowly.

## The API

Ollama exposes an OpenAI-compatible API on port 11434, so most existing libraries work unchanged:

```python
from openai import OpenAI

client = OpenAI(base_url="http://localhost:11434/v1", api_key="ollama")

resp = client.chat.completions.create(
    model="qwen3:8b",
    messages=[{"role": "user", "content": "Explain this error: ..."}],
)
print(resp.choices[0].message.content)
```

## Using it as a private backend

Point your AI tools at your local model and they stop sending your data to a third party:

```bash
export ANTHROPIC_BASE_URL=http://localhost:11434
export OPENAI_BASE_URL=http://localhost:11434/v1
```

Any tool that respects those variables can run fully locally.

## The honest gripes

- **Quality gap.** Frontier hosted models are meaningfully better at complex reasoning
- **Hardware.** A 7B model needs roughly 8–12 GB of memory to run comfortably. Apple Silicon handles this beautifully; on NVIDIA without enough VRAM it falls back to slow CPU inference
- **Model management is manual.** Pulling, versioning and deleting models is on you
- **No hosted fallback.** If your local model can't handle a request, you have no automatic upgrade path

## Verdict

Essential if you care about cost or privacy, and a genuinely useful complement to hosted models — use the local one for routine work and the hosted one for the hard problems.

## Where to go next

- [Claude Code](/tools/claude-code/) — runs against local models via Ollama for private coding
- [MCP server](/plugins/mcp-server/) — expose your local models to any MCP client
