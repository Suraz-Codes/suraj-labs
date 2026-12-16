---
title: "How I Test an AI Tool Before I Recommend It"
description: "Every tool on this site went through the same checklist. Here it is, so you can run it yourself before you install anything."
date: 2026-12-05
categories: ["Guides"]
featured: true
tags: ["process", "reviews", "methodology", "ai-tools"]
---

A list of AI tools is worth nothing if nobody checked them. This is the exact process I run before anything appears on this site.

## 1. Does it solve a problem I actually have?

The first filter kills most tools. Not "is this impressive" — "did I reach for it three times in two weeks?" A tool that's brilliant for someone else but irrelevant to my workflow still doesn't belong here.

If I can't name the specific task, it doesn't get listed.

## 2. What does the free tier actually give you?

This matters more than any feature comparison, because that's what determines whether you'll actually use it.

- Is it a usable free tier, or a demo that forces you to pay?
- Does it require a card to start?
- What's the hard limit — requests, minutes, tokens?
- Does the free tier expire after 7 days?

**A tool with a generous free tier beats a better tool behind a paywall.** You'll use the free one.

## 3. How long did setup actually take?

I time it. From "I decided to try this" to "it's doing something useful."

- Under 10 minutes: excellent
- 10–30 minutes: acceptable if the payoff is real
- Over an hour: I note it honestly, because that's a real cost

## 4. What happens when it's wrong?

The test that separates good tools from demos:

- Does it hallucinate confidently, or admit uncertainty?
- Does it show its work — the sources, the reasoning, the diff?
- If it writes code, can you review it before it lands?

A tool that fails visibly is fine. A tool that fails invisibly is dangerous.

## 5. What are the privacy terms?

For anything that touches your code, documents or customer data:

- Where does the data go, and for how long?
- Is it used to train the vendor's models by default?
- Is there a setting to turn that off, and does it actually work?
- Is there a local or self-hosted option?

I run [Ollama](/tools/ollama/) precisely because this question has a clean answer: your data goes nowhere.

## 6. What does it cost at real usage?

I check the pricing page against actual usage, not the marketing page.

- Per-seat vs per-request pricing
- What happens when you hit a limit mid-task
- Whether the free tier survives month two
- Whether a price change would break the workflow

## 7. Does it still work a month later?

The one most review sites skip. Tools churn. I revisit each listing after 30 days and remove anything that has degraded, changed pricing unpleasantly, or been abandoned.

## The scoring

I don't publish numeric scores — they imply a precision I don't have. Instead each listing answers four questions:

| Question | What it tells you |
|---|---|
| **Who is it for?** | Whether it's relevant to you |
| **How do I start?** | Whether the setup is worth your time |
| **What's the catch?** | The honest downside |
| **What do I use it alongside?** | The alternatives worth comparing |

## Why bother?

Because the AI tools market is full of listicles that rank by affiliate commission rather than utility. If every site did that, there'd be no signal left.

This site is deliberately small. If a tool doesn't earn its place, it doesn't go in. Over time that means the list stays shorter than every other list — and more useful.

## Try it yourself

Pick a tool you're curious about and run these seven questions against it. Most of the time, you'll learn more in twenty minutes of testing than from an hour of reading reviews.

## Where to go next

- [The tools](/tools/) — everything that passed the filter
- [The plugins](/plugins/) — the extensions and integrations worth adding
