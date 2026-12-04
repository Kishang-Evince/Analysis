# site.json schema

All text is plain. `**bold**` is the only markup allowed. Paths to `.mmd` files are relative to the folder that holds `site.json`.

## Top level

| Field | Type | Notes |
| --- | --- | --- |
| `title` | string | Browser tab title |
| `brand` | string | Sidebar heading. Wrap one word in `**` to colour it green |
| `subtitle` | string | One short line under the brand |
| `home` | object | See below |
| `agents` | array of 1 to 4 | See below. Each agent is a full, separate set of pages |

## home

| Field | Type |
| --- | --- |
| `title`, `lead` | string. `lead` tells the reader to pick an agent in the menu |
| `one_line` | string. The whole idea in one or two sentences |
| `together` | Required when there are 2 or more agents: `{ lead, flow: [{icon, label}] (5 to 7), why, shared: [{title, body}] (2 to 4) }` |

The agent cards on Home are built from each agent's `card`.

## agents[]

| Field | Type |
| --- | --- |
| `id` | short lowercase id, used in the address, for example `cop` gives `#cop-overview` |
| `nav` | menu group label and Home card title |
| `card` | `{ icon, kind, body }` for the Home card. `kind` is `green` or `blue` |
| `title`, `lead` | string. `lead` names the proper agent name in bold |
| `one_line` | string. The agent's whole story in one or two sentences |
| `decided` | 4 to 6 of `{ title, body, kind }`. Use `kind: "stop"` for a hard limit such as no patient data |
| `wont` | 3 to 5 strings. Things the agent will not do. Take them from the mandatory checkpoints |
| `steps` | 6 to 9 strings in time order |
| `tables` | optional list of `{ title, intro, head: [], rows: [[]] }`, at most 2 |
| `diagrams` | 2 to 3 of `{ id, mmd, caption, heading, nodes }`. `heading` is optional. `id` must be unique across the whole site |
| `questions` | `{ lead, list, answered, assumptions }`. See below |
| `faq` | 6 to 8 of `{ q, a }` |
| `glossary` | 10 to 14 of `["Word", "Simple meaning"]` |
| `flashcards` | 8 to 10 of `["Question", "Answer"]` |

### questions

- `list`: every still-open question for this agent, as `{ q, note }`.
- `answered`: optional, questions the client has already answered, as `{ q, a }`.
- `assumptions`: strings. Anything we decided or read into an answer, and anything parked until the client confirms.

Move a question from `list` to `answered` when the client replies, or to `assumptions` when you park it. A question that applies to both agents is written once for each agent.

### diagrams[].nodes

An object with one entry per box: `"KEY": ["Title", "One or two plain sentences"]`.

- Flowchart: `KEY` is the node id in the `.mmd` file, for example `B1`. Group (subgraph) ids need no entry.
- Sequence chart: `KEY` is the actor name exactly as it appears in the chart (for example `Triage agent`), and `m0`, `m1`, `m2` and so on for each message in order.

The build warns if a box has no description.
