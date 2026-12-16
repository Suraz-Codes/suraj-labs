---
title: "Obsidian Plugins"
description: "The eight Obsidian plugins that actually earn their place in my vault — Dataview, Templater, Tasks, Git and four more, with honest notes on what each is for."
date: 2026-09-28
categories: ["Productivity"]
install: "Community plugins"
for: "Obsidian"
url: "https://obsidian.md/community"
tags: ["obsidian", "notes", "markdown", "plugins", "productivity"]
featured: true
---

Obsidian's core is intentionally minimal. The power is in the plugins — but there are over a thousand, and most are either abandoned or solve a problem you don't have. These are the ones I've kept.

## 1. Dataview — query your notes like a database

The one plugin that changes how you use the vault. It treats frontmatter and tags as a table and renders live queries.

````markdown
```dataview
TABLE status, deadline
FROM #project
WHERE status != "done"
SORT deadline ASC
```
````

Build a live dashboard of every active project, every note tagged `ai-tools`, everything created this month. No manual updating — it re-renders on every change.

**Watch out for:** large vaults get slow. Dataview on 5,000+ notes with complex queries will make Obsidian stutter.

## 2. Templater — scriptable note creation

Templates with real logic: JavaScript functions, prompts, date calculations, file moves.

````markdown
<%*
const title = await tp.system.prompt("Note title");
const type = await tp.system.suggest(["project", "meeting", "idea"], "Type");
await tp.file.rename(title);
await tp.file.paste(`---
type: ${type}
created: ${tp.date.now("YYYY-MM-DD")}
---`);
%>
````

**Watch out for:** it's powerful enough to mess up your vault structure. Test in a scratch vault first.

## 3. Tasks — todo management inside your notes

Recurring tasks, due dates, priorities, and a queryable list across every note.

````markdown
```tasks
not done
due before in 7 days
sort by due
```
````

Put that block on a dashboard page and you have a unified todo list across the entire vault — without a separate app.

**Watch out for:** if you also use a dedicated task app, this becomes a second source of truth. Pick one.

## 4. Obsidian Git — version control for your vault

Every change committed to a Git repo. Undo anything, sync across devices, and keep a full history of your notes.

Settings worth changing:

```yaml
autoSaveInterval: 60
autoPushInterval: 120
commitMessage: "vault: {{date}}"
```

**Watch out for:** merge conflicts on sync are real, especially on mobile. Keep the interval conservative.

## 5. QuickAdd — capture in one hotkey

A configurable macro system. One shortcut creates a note, fills the template, applies the right folder and adds tags — based on which "capture" you pick.

**Watch out for:** the config file gets complex fast. Name your choices well.

## 6. Tasks + QuickAdd combined

The two together are the capture-and-process loop: QuickAdd files the thought instantly, Tasks reminds you what to do about it.

## 7. Excalidraw — diagrams inside the vault

A full whiteboard that saves as a drawing file. Because it's a native vault file, you can link to it, embed it in notes and search it like any other note.

## 8. Style Settings — make it look right

Toggles dozens of Obsidian theme variables from a settings pane: font sizes, line widths, heading spacing, tab size. Turns a stock theme into something you actually want to look at all day.

## The install

Settings → Community plugins → turn off Restricted Mode → Browse → search the plugin name → Install → Enable. Then read the plugin's own docs before configuring it deeply.

## My honest ranking

If you only install three: **Dataview**, **Templater**, **Tasks**. Those three cover 80% of the value. The rest is polish.

## Where to go next

- [Obsidian](/tools/obsidian/) — the app itself
- [Notion](/tools/notion/) — the alternative if collaboration matters more than ownership
