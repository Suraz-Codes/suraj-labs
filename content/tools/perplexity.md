---
title: "Perplexity"
description: "An AI search engine that gives you sourced answers instead of guesses. Every claim links back to a real page — the fastest way to research anything with citations."
date: 2026-11-12
categories: ["Research"]
pricing: "Free tier + $20/mo Pro"
license: "Proprietary"
for: "Web, iOS, Android, Chrome extension"
url: "https://perplexity.ai"
affiliate: ""
tags: ["research", "search", "citations", "fact-checking", "productivity"]
featured: false
---

Perplexity answers your question and shows you where each part came from. That single design decision — citations inline, not bolted on — makes it the only AI search tool I trust for factual work.

## Where it beats a normal search engine

- **Synthesis, not just links.** You get the answer, then the sources
- **Comparable tables.** Ask for a comparison and it builds a real table from what it found
- **Follow-up that keeps context.** "What about the EU version?" works without restating the whole question
- **Source quality filters.** You can restrict to academic papers, news from a date range, or specific domains

## What it's genuinely good for

- **Researching a topic before writing about it** — this is my main use
- **Comparing products** — it builds the spec table and links every row
- **Checking facts** — if a claim has no citation, that's a signal it couldn't find support
- **Learning something unfamiliar** — faster than reading ten search results

## The Search API

There's a real API with search-grounded results, which is what you want if you're building anything on top:

```python
from openai import OpenAI

client = OpenAI(
    base_url="https://api.perplexity.ai/chat/completions",
    api_key=PERPLEXITY_API_KEY,
)

resp = client.chat.completions.create(
    model="sonar-pro",
    messages=[{"role": "user", "content": "Latest CVEs in OpenSSH"}],
)
print(resp.choices[0].message.content)
```

## The honest gripes

- **It can still be wrong.** Citations make errors *findable*, not impossible. Always open the source before you trust a specific number
- **Pro model limits.** The free tier uses a smaller model with fewer searches per day
- **Premium source bias.** It sometimes leans on paywalled or SEO-farm sources. Check the domain, not just the citation
- **Cost.** The API is priced per request and can get expensive at scale
- **Less useful for evergreen/local queries** than a real search engine

## Verdict

The best first stop for research. Pair it with a real search engine for anything you need to verify, and it's a genuine second brain.

## Where to go next

- [Obsidian](/tools/obsidian/) — keep what you find
- [n8n](/tools/n8n/) — automate research pipelines
