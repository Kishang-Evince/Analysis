# Content rules

## Who you are writing for

A busy, non-technical stakeholder who has not read the proposals. After five minutes they should know what each agent does, who it helps, what it will not do, and what is still undecided.

## How to think before writing

1. **Source first.** Every fact must be traceable to a proposal, the user stories, the requirements summary or the transcript. If it is not there, leave it out or mark it as an assumption.
2. **Separate three things.** Decided (the client said it), assumed (we chose it, to be confirmed), open (needs an answer). Decided goes on the Overview. Assumed and open go on Questions and assumptions. Never mix them.
3. **Lead with the person.** Describe what happens to the requester, the approver or the team, not how the system is built.
4. **Show the loop.** For two or more agents, the "work together" page must show how output of one becomes input of the other.
5. **Limits are features.** The "will not do" list comes from the mandatory checkpoints and the compliance boundary. State them plainly.
6. **No estimates.** Do not add effort, cost or dates unless the source has them.
7. **Do not copy tables whole.** Keep the 4 to 6 rows that explain the idea. The full detail stays in the proposal.

## Writing style

- Plain words. Aim for a reading level of about grade 7. Prefer "send" to "transmit".
- One idea per sentence. 20 words or fewer.
- Use the proper names from the sources. Say the proper name once in the lead, then the short name.
- Spell out an acronym once if the sources do not already make it clear.
- No em dash and no semicolon. Use a full stop or a comma.
- No emojis except the two Overview card icons and the "work together" flow icons.
- Do not use the words "leverage", "utilize", "seamless", "robust" or "cutting-edge".
- Steps start with who or what acts: "The agent reads...", "Evince sends...".

## Keeping the agents apart

- Every question, term, FAQ and card belongs to exactly one agent. If both agents need it, write it twice in that agent's own words.
- Home holds only what is truly shared: the agent cards, the big idea, the joint flow and the shared pieces.
- Use the same section recipes for each agent so the two groups read alike.

## Section recipes

- **Home agent cards:** one per agent. Body is two sentences: what it reads or takes in, then what it gives back.
- **One line idea:** on Home, the whole story from first request to credit. On an agent page, that agent's story in two sentences.
- **Decided:** decisions the client made on the call or in writing. Keep titles to 1 to 3 words.
- **Steps:** 6 to 9. First step is the trigger. Last step is the result or the feedback loop.
- **Tables:** at most two per agent. One routing or role table is usually enough.
- **Will not do:** start each item with a verb. Four items is the usual number.
- **FAQ:** build from the decisions, the checkpoints and the open questions. Each answer is one to three sentences. Order: most likely first.
- **Glossary:** only words that appear on the site. One sentence each. Alphabetical order is not needed. Put the most common first.
- **Flashcards:** facts that stick. Questions short, answers one sentence.
- **Box descriptions:** a short title (2 to 5 words) and one or two sentences. Say what it is, then what happens there, then who is involved when that matters.

## Mermaid rules

- Use `flowchart LR` for a long left-to-right process and `flowchart TD` for a decision tree. Use `sequenceDiagram` for a worked example.
- 14 boxes or fewer per chart. Split a bigger chart in two.
- Always quote labels: `A1["Evince production release email"]`.
- Short stable ids: inputs `A1`, process `B1`, outputs `O1`, people `U1`, groups `IN`, `AG`.
- Labels are 12 words or fewer. Use plain words, not code words.
- Decisions use `{ }`. Stores use `[( )]`. Give the "no" path and the "yes" path a label.
- No semicolons and no em dashes inside labels.
- Group related boxes with `subgraph ID["Title"]` and `direction TB` or `LR`.
- Per agent: one main flow, one second chart only if it adds something, one worked-example sequence chart with 5 to 8 messages.
