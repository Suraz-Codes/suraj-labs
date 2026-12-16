---
title: "Building a Local-First AI Workflow"
description: "How I run AI coding tools against models on my own machine — no API bill, no code leaving the box, and a setup that takes one afternoon."
date: 2026-12-02
categories: ["Automation"]
pricing: "Free"
install: "Docker + Ollama"
for: "Windows, macOS, Linux"
url: "https://ollama.com"
tags: ["local-ai", "ollama", "privacy", "self-hosted", "workflow"]
---

The default assumption in AI tooling is that your code goes to a company. You can opt out entirely, and for a lot of work the local option is good enough.

## The three pieces

1. **Ollama** — runs open-weight models locally
2. **Continue** or **Claude Code** — the client that talks to them
3. **A model that fits your hardware** — the part people get wrong

## Step 1: install Ollama

Download from [ollama.com](https://ollama.com) and verify:

```bash
ollama --version
ollama pull qwen3:8b
ollama run qwen3:8b
```

If that runs and responds, your hardware is capable enough.

## Step 2: size the model to your machine

Check what you actually have:

```bash
# RAM
free -h          # Linux
wmic computersystem get TotalPhysicalMemory  # Windows

# NVIDIA GPU + VRAM
nvidia-smi
```

| Your hardware | Model to use | Notes |
|---|---|---|
| 8 GB RAM, no GPU | `qwen3:0.6b` | Usable but weak |
| 16 GB RAM, no GPU | `qwen3:4b` | Slow on CPU |
| 16 GB RAM + 8 GB VRAM | `qwen3:8b` | The sweet spot |
| 32 GB RAM or VRAM | `qwen3:14b` | Good quality |
| 64 GB or a 24 GB GPU | `qwen3:32b` | Near-frontier quality |
| Apple Silicon 16 GB | `qwen3:8b` | Excellent — unified memory |

**Apple Silicon is the easiest path.** The GPU shares memory with the CPU, so an M-series Mac runs larger models than an NVIDIA card with the same total RAM.

## Step 3: point your client at it

### With Continue

```yaml
# ~/.continue/config.yaml
name: Local
version: 1.0.0
schema: v1
models:
  - name: Qwen3 8B
    provider: ollama
    model: qwen3:8b
    apiBase: http://localhost:11434
    roles: [chat, edit, apply]
```

### With Claude Code

```bash
export ANTHROPIC_BASE_URL=http://localhost:11434
export ANTHROPIC_API_KEY=ollama
claude
```

### With n8n

Add the Ollama node, point it at `http://localhost:11434`, pick `qwen3:8b`.

## Step 4: use it for the right tasks

Local models are good at:

- Classifying and routing (support tickets, labels, intents)
- Extracting structured data from text
- Summarising
- Simple code explanation and boilerplate generation
- Drafting from a template

They're weak at:

- Complex multi-step reasoning
- Long-context architectural decisions
- Subtle debugging
- Anything where you'd notice the quality drop

**The hybrid approach is the real answer.** Route routine work locally, send hard problems to a hosted model. That's a workflow decision, not a technical one.

## The cost reality

| Setup | Monthly cost |
|---|---|
| Fully local | Electricity only (~$2–5) |
| Hosted API for everything | $20–200+ depending on usage |
| Hybrid | Usually under $20 |

**Cost per million tokens on a good hosted model runs into tens of dollars.** A team of five running agents all day can spend real money monthly. Local removes that line item entirely.

## The honest gripes

- **Quality gap is real.** A local 8B model will not match a frontier model on hard reasoning
- **Model switching is manual.** You pick one model per session
- **No context caching, no tool use parity.** Hosted models get better tooling support
- **Setup friction is real.** But it's an afternoon, once

## Verdict

Worth the setup if code confidentiality matters to you, or if API costs are becoming noticeable. Combine it with a hosted model for the hard 20% and you get both privacy and capability.

## Where to go next

- [Ollama](/tools/ollama/) — the runtime
- [Continue](/tools/continue/) — the VS Code client
- [n8n](/tools/n8n/) — automate with local models
