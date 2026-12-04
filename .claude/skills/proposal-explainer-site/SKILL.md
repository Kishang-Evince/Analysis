---
name: evince-proposal-explainer-site
description: Build a simple, NotebookLM-style explainer website (one HTML file) from a set of proposal documents, user stories and Mermaid diagrams. Use when asked to turn agent or project proposals into an easy-to-understand site, a stakeholder explainer, or "the site like NotebookLM". It fixes the design, the side menu and the writing rules so every site looks and reads the same.
---

# Proposal explainer site

Turns proposal documents into one self-contained `index.html` that a non-technical person can understand in minutes. The design, the side menu and the writing rules are fixed on purpose. You supply content. The build script supplies everything else.

## What you produce

1. A content file `site.json` (schema in `reference/site-schema.md`).
2. One Mermaid `.mmd` file per diagram, kept next to it.
3. The built site `site/index.html`, made by `scripts/build.py`. Charts are inlined, so there are no network requests.

## Fixed structure (do not add or remove menu items)

The side menu has a **Home** item, then one **group of 7 pages per agent**. Each agent's data is kept separate: its own overview, steps, charts, questions, FAQ, glossary and flashcards. The item count is `1 + 7 x N`, where N is the number of agents (or features) explained. N is 1 to 4. With two agents the menu has 15 items.

| Menu item | Where | Content |
| --- | --- | --- |
| Home | once | One card per agent, the big idea in one line. With 2 or more agents it also shows how they work together and the shared pieces |
| Overview | each agent | One line idea, 4 to 6 decided points, 3 to 5 "will not do" |
| How it works | each agent | 6 to 9 steps, then at most 2 tables |
| Diagrams | each agent | 2 to 3 clickable, zoomable charts |
| Questions and assumptions | each agent | Still open, already answered, and assumptions (parked items) |
| FAQ | each agent | 6 to 8 questions |
| Glossary | each agent | 10 to 14 terms |
| Flashcards | each agent | 8 to 10 cards |

Each agent group in the menu can be folded. Do not invent extra pages such as Timeline, Pricing or Team. If the source has no timeline, the site has none. Never put one agent's question, term or card on another agent's pages. Facts that belong to both live on Home.

## Process

1. **Read everything first.** Read every proposal, the user stories, the diagram sources, the requirements summary and the transcript if there is one. Do not start writing from memory of an earlier chat.
2. **Plan.** List the agents, then for each agent its own open questions, answered questions and assumptions straight from the sources. Split a shared question into one per agent. Decide the diagrams: for each agent, one main flow, one second chart only if it adds something (who uses it, or a weekly loop), and one worked-example sequence chart. Keep each to 14 boxes or fewer.
3. **Write the Mermaid files** following `reference/content-rules.md` (Mermaid section). Use short stable ids such as `A1`, `B3`.
4. **Write `site.json`** following the schema and the writing rules. Every box in every chart needs a description in `nodes`.
5. **Build.**
   ```bash
   python3 .claude/skills/proposal-explainer-site/scripts/build.py PATH/TO/site.json
   ```
   The result is `site/index.html` next to `site.json`. The script prints `WARNING:` lines when a count is off, a box has no description, or a forbidden character is present. Fix every warning. A clean build prints none.
6. **Check it in a browser** using the checklist below.
7. **Report** the menu items, the number of charts and boxes, anything you could not verify, and the open questions that still need an answer.

## Verification checklist

- Build exits 0 with no warnings.
- The side menu has `1 + 7 x N` items in N groups, and each group folds.
- Click one box in each chart. A details panel under the chart shows a title and a description.
- Zoom in with the plus button, then Fit. Drag a zoomed chart. The page does not grow sideways.
- The menu button hides and shows the side menu.
- Resize to phone width. The menu becomes a strip and the content does not overflow.
- Switch light and dark. Text stays readable.
- No em dash and no semicolon anywhere in the visible text.

## Dependencies

- Python 3.
- Node with Mermaid CLI: `npm install -g @mermaid-js/mermaid-cli`. If Chrome is not found automatically, pass `--chrome /path/to/chrome`. Pass `--mmdc /path/to/mmdc` if it is not on the path.

## Rules that never change

- Never edit `scripts/template.html` for one project. If the design needs to change, change it for all sites and update `reference/design-spec.md`.
- Never add a fact that is not in the sources. Mark anything you inferred as an assumption.
- Never put patient, resident or personal details in any text.
- Keep the user's spelling and names from the sources.

## Files

- `scripts/build.py` builds the site. `scripts/template.html` holds the design and behaviour.
- `reference/site-schema.md` describes `site.json`.
- `reference/content-rules.md` holds the thinking and writing rules and the Mermaid rules.
- `reference/design-spec.md` records the fixed design.
- `examples/perimeter-agents/` is a complete worked example (two agents, 15 menu items, 5 charts, 49 clickable boxes). Copy it as a starting point.
