---
title: "VS Code AI Extensions"
description: "The four VS Code extensions worth installing for AI work — Continue, Cline, Roo Code and GitHub Copilot — compared honestly on privacy, cost and capability."
date: 2026-10-20
categories: ["Coding Agent"]
pricing: "Mixed — free to paid"
install: "VS Code marketplace"
for: "VS Code"
url: "https://code.visualstudio.com/docs/editor/extensions.html"
tags: ["vscode", "coding-agent", "extensions", "open-source", "privacy"]
---

You don't need to move to a different editor to get good AI. VS Code has a serious extension ecosystem, and these four are the ones I'd actually consider.

## Continue — open source, bring your own model

Full IDE assistant plus tab autocomplete, configured in YAML, working against any provider including a local Ollama model. Nothing leaves your machine if you point it locally.

**Best for:** privacy and model choice. Apache 2.0, no telemetry you can't disable.

**Weakness:** you maintain the config. Provider and model-name changes are your problem.

→ [Full notes](/tools/continue/)

## Cline — autonomous agent in the editor

Gives the model a set of tools — read file, write file, run command, search — and lets it work through a task on its own, asking permission before each action. It shows every diff and every terminal command.

**Best for:** multi-file changes inside the IDE, with visible control over what the agent does.

**Weakness:** it burns tokens. A long task can hit substantial API usage. The provider-agnostic setup also means you're not locked into one vendor.

## Roo Code — the open-source fork with more modes

A fork of Cline with more configuration: switch between "architect" mode (plans first) and "code" mode (executes), and point it at local models.

**Best for:** people who want Cline's autonomy but with more control over how it plans and which model it uses.

**Weakness:** it's a fork — check that the project is actively maintained before depending on it.

## GitHub Copilot — the default choice

The most polished tab-completion experience available, and the one that just works. Deep VS Code integration, multi-file editing, and it now includes an agent mode.

**Best for:** people who don't want to configure anything and want good completion right now.

**Weakness:** subscription ($10/mo individual), and it's closed. Your code goes to GitHub/Microsoft, which matters if you work on client projects or anything under NDA.

## Which one should you pick

| If you… | Use |
|---|---|
| Work on confidential code and want zero data leaving | **Continue** + [Ollama](/tools/ollama/) |
| Want an autonomous agent but stay in VS Code | **Cline** or **Roo Code** |
| Just want it to work, today, with no setup | **GitHub Copilot** |
| Want the strongest agent experience overall | Move to [Cursor](/tools/cursor/) or [Claude Code](/tools/claude-code/) |

## A note on cost

Extensions like Cline and Roo Code are **free to install** but they drive API calls on your account. Set a spending limit in your provider dashboard before you leave an agent running unattended — an agent that loops can generate a surprising bill.

## My honest recommendation

Start with **Continue** and a local [Ollama](/tools/ollama/) model. It costs nothing, sends nothing anywhere, and if you outgrow it you'll know exactly which hosted model you want to switch to — because you'll know what your hardware can and can't do.

## Where to go next

- [Continue](/tools/continue/) — detailed setup
- [Ollama](/tools/ollama/) — local models
- [Claude Code](/tools/claude-code/) — the terminal agent, often stronger than any IDE extension
