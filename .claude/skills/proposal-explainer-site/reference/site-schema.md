# site.json schema

All text is plain. `**bold**` is the only markup allowed. Paths to `.mmd` files are relative to the folder that holds `site.json`.

## Top level

| Field | Type | Notes |
| --- | --- | --- |
| `title` | string | Browser tab title |
| `brand` | string | Sidebar heading. Wrap one word in `**` to colour it green |
| `subtitle` | string | One short line under the brand |
| `overview` | object | See below |
| `agents` | array of 1 to 4 | See below |
| `together` | object | Required only when there are 2 or more agents |
| `questions` | object | See below |
| `faq` | array of 6 to 8 | `{ "q": "", "a": "" }` |
| `glossary` | array of 10 to 14 | `["Word", "Simple meaning"]` |
| `flashcards` | array of 8 to 10 | `["Question", "Answer"]` |

## overview

| Field | Type |
| --- | --- |
| `title`, `lead` | string |
| `cards` | 2 to 3 of `{ icon, title, body, kind, link }`. `kind` is `green` or `blue`. `link` is an agent `id` |
| `one_line` | string. The whole idea in one or two sentences |
| `decided_heading` | string. Default "What is already decided" |
| `decided` | 4 to 6 of `{ title, body, kind }`. Use `kind: "stop"` for a hard limit such as no patient data |

## agents[]

| Field | Type |
| --- | --- |
| `id` | short lowercase id, used in the address, for example `cop` |
| `nav` | menu label |
| `tag` | small label such as "Agent 1" |
| `title`, `lead` | string. `lead` names the proper agent name in bold |
| `steps` | 6 to 9 strings in time order |
| `tables` | optional list of `{ title, intro, head: [], rows: [[]] }` |
| `diagrams` | 2 to 3 of `{ id, mmd, caption, heading, nodes }`. `heading` is optional and is shown above the chart |
| `wont` | 3 to 5 strings. Things the agent will not do. Take them from the mandatory checkpoints |

### diagrams[].nodes

An object with one entry per box: `"KEY": ["Title", "One or two plain sentences"]`.

- Flowchart: `KEY` is the node id in the `.mmd` file, for example `B1`. Group (subgraph) ids need no entry.
- Sequence chart: `KEY` is the actor name exactly as it appears in the chart (for example `Triage agent`), and `m0`, `m1`, `m2` and so on for each message in order.

The build warns if a box has no description.

## together

`title`, `lead`, `flow` (5 to 7 of `{ icon, label }`), `why` (string), `shared` (2 to 4 of `{ title, body }`).

## questions

`title`, `lead`, `list` (every open question, as `{ q, note }`), `assumptions` (every assumption, as strings).
