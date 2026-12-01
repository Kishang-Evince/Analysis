# Names used by Outlook Action Board V2

One place that says what each name means and which ones must never change.

## What the user sees

| Thing | Name on screen | Where the name comes from |
|---|---|---|
| The agent | Outlook Action Board V2 | Glean agent title |
| The board in chat | Action Board | Glean card label for the board canvas |
| The emailed brief, card in chat | Brief | Glean's own fixed label, four rename attempts failed (limitations.md) |
| The emailed brief, page heading | Morning brief or End-of-day brief | `<h1>` in chat_ui.py and email_ui.py, pinned by tests |
| The emailed brief, HTML title | Email Brief: Morning, Dec 1, 2026 | `<title>` in email_ui.py, pinned by test_email_mode |
| The emailed brief, subject | Daily brief: morning, Dec 1, 2026 | email-brief sub-agent, Step 4 |
| Email buttons | Glean Agent (top), Outlook (each card) | email_ui.py |
| Chat button | Open in Outlook (each card) | chat_ui.py |

## Sub-agents (called by name from the main instruction)

email-brief, draft-writer, meeting-prep, notes-keeper, style-profiler.
Convention for every sub-agent and skill: lowercase words joined by hyphens. email-brief was Email Brief until 2026-12-01 and brief-builder before that. The main instruction calls each sub-agent by its exact name, so a rename changes the sub-agent form, the main instruction and the repo mirrors in one pass.

## Skills (read by path /home/user/skills/<name>/)

board-layout-v2, ignore-actions, triage-board, brief-ui.
The folder name is part of the path in the main instruction and in render.py, so a skill is never renamed.

## Strings that other parts depend on (change all consumers together or not at all)

| String | Consumers |
|---|---|
| `Daily brief:` and `Weekly brief:` subject prefix | Main instruction Step 1 own-brief filter, triage.py BRIEF_PREFIXES, style-profiler skip list, email-brief Step 4 subject |
| `Brief: Ignored` category | ignore-actions, render.py |
| `board.json` at /home/user/output | brief-ui, triage-board gate, main instruction Steps 9 and 10 |
| The word `FILE` as the BOARD part of the email-brief call | Main instruction Step 10 sends it, email-brief Step 1 copies /home/user/output/board.json when it sees it. Nothing is pasted, so board size no longer matters. |
| Sub-agent and skill names above | Main instruction steps, render.py GATE path |
| `<h1>` and `<title>` text | tests in skills/brief-ui/tests |

## Wording rule for instruction text

Say "the main agent" instead of the agent's own name inside sub-agent instructions, so a rename of the agent cannot make them stale.
