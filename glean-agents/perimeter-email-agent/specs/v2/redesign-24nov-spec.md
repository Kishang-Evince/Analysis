# Design: Outlook Action Board V2 redesign (24-Nov-2026 client feedback)

Date: 2026-11-27. Status: draft for approval. Path: architectural (merges two render skills into one, changes the run-form inputs, edits the agent main text).
Agent: "Outlook Action Board V2" draft, id 9953ac0a90ab49c9b72298bfd3b89815. The published agent is not touched.

## 1. Goal

Make the chat board and the emailed brief one and the same UI, cut the inputs down to what a user needs, design the two sections that are still raw, and keep the chat view clean. Source of the client feedback: 24-Nov-2026.

Success: the chat board and the email use one renderer and look the same (chat adds only the buttons). The run form has fewer, clearer inputs. Meeting prep and Commitments are laid out like the other sections, not as markdown. The chat no longer shows the agent's step and reasoning messages.

## 2. The client asks and how each is met

| # | Ask | Met by |
|---|---|---|
| 1 | Email: link to open the report in Glean | Already in email. Add the same link to the chat header (Task A3) |
| 2 | Email: more concise layout | Fold the per-card meta into one line (Task A5) |
| 3 | Chat: same HTML format as email | One renderer, two modes (Tasks A1-A3) |
| 4 | Chat: batch Ignore | Multi-select plus one message `Ignore 2,5,7`, one approval (Task A6) |
| 5 | Chat: hide the agent's processing messages | Glean main-text or setting (Task B6, pending spike) |

Extra asks from the same review:
- Remove the KPI tiles. The canonical design is the current email template, which has no tiles. **Decision reversed on 2026-11-30:** the tiles work correctly and stay in both modes, see section 10.
- Design Meeting prep and Commitments (both are raw in chat today) (Task A4).
- Input-field changes (Track B).
- A manual test checklist the user runs.

## 3. Architecture

One skill `brief-ui` replaces `brief-render` and `board-widget`.

```
render.py board.json out.html --mode email|chat
```

- Shared layer: the card, the section, the summary line, the section titles, the "Open the live board in Glean" link. One set of HTML fragments and one CSS. This is the one place the look is defined, so the two outputs cannot drift. This drift is what the client is reporting.
- `email` mode: table layout, inline CSS, email safe. No JavaScript, no iframe, no form, no button. The live-board link is a plain anchor.
- `chat` mode: the same card and section HTML, plus the Ignore and Undo buttons, the multi-select, and the live-board link. Opened with Open File In Canvas. Buttons only send the chat message `Ignore N` or `Undo N`, exactly as board-widget does today.
- KPI tiles stay in both modes (decision reversed 2026-11-30, see section 10), computed by the script, never written by the model.
- The canonical visual is the current `brief-render` email output, with its tiles kept. Chat is made to match it.

### Schema

The contract is today's board-widget schema (it is already a superset of brief-render's), minus the parts removed here:

- Drop `weekly` (mode removed, see Track B). `mode` is `morning` or `end-of-day` only.
- Keep the tile logic (decision reversed 2026-11-30). The script still writes the tile row in both modes.
- Keep `cid`, `ignored`, `hidden`, `partial`, and the per-card `email`/`received`/`preview`/`link`/`draft`.
- `email` mode ignores the chat-only keys (`ignored`, buttons, the live-removal cid logic); `cid` is not required for email.

The `asOf` value is always the real current date (AS_OF_DATE input removed, Track B).

## 4. Repo tasks (Track A)

**A1 Shared component layer + renderer skeleton.** New skill dir `skills/brief-ui`. `render.py` takes `--mode`. Shared fragments for card, section, summary, header, live-board link, built once and used by both modes. Golden-board test: both modes emit byte-identical card and section inner HTML.

**A2 Email mode.** Port brief-render's email-safe wrapper (table, inline CSS) and the live-board link. Test: output has no `<script>`, `<iframe>`, `<form>`, `<button>`; the link is present on a non-empty morning or end-of-day board.

**A3 Chat mode.** Canvas wrapper, the shared cards, the Ignore/Undo buttons, and the live-board link in the header (item 1). `--ignore N[,N]` and `--undo N` keep today's board-widget behaviour (take cards out, renumber, rewrite board.json, keep the "Ignored this session" list and the hidden note). Test: buttons carry `Ignore N`/`Undo N`; the link is present; `--ignore`/`--undo` rewrite board.json.

**A4 Meeting prep and Commitments design.** Both sections get a laid-out form, not markdown.
- Meeting prep: one block per meeting with title, time, and the open points as short lines, in the card style. No literal `**` or leading `-`.
- Commitments: "Mine" and "Others owe me" as rows with who / what / due / status, the overdue state marked, matching the waiting-card row style.
- Both modes. Test: a board with meeting and commitment data renders no `**` and no leading `- ` in the output.

**A5 Concise email.** Fold `original`, `latest`, and `more` into one meta line per card. Compact the card so it reads in fewer rows. Exact fields folded are listed in the task's test.

**A6 Batch Ignore.** Chat mode: a checkbox on each card and one "Ignore selected" button that sends a single message `Ignore 2,5,7`. Extend `ignore-actions`: `Ignore N` grammar becomes `Ignore N[,N...]` for distinct cards (today the comma list is only for duplicate cards of one item). Resolve every listed card, collect all their messages, then call Update email message for all of them in one step so Glean shows one approval card, then re-render once. Test: three distinct cards in one `Ignore` message produce one approval batch and one re-render.

**A7 Main-text and skill edits (input changes land in the repo copy).** Edit `stage-1.md` (the repo main-text source) and the layout skill:
- Remove `AS_OF_DATE`: `asOf` is the current date.
- Remove `FOCUS` and its display-filter paragraph.
- Merge `LOOKBACK_DAYS` + `READ_DAYS` into one `DAYS` input (options 3, 7, 14, default 7). The one value is both the query window and the read cutoff.
- `MODE`: options `morning`, `end-of-day` only. Remove `auto` and `weekly`, and the weekly branches in Steps 8E/8F/9/10 and the layout skill.

**A8 Cutover.** Point Step 9 and the ignore-actions re-render calls at `brief-ui`. Update `build_zip.py`, the skill zips, the tests, and `user-guide.md`. Retire `brief-render` and `board-widget` (keep their zips until the cutover run passes).

## 5. Glean builder tasks (Track B, applied in the builder with the user signed in)

| # | Change |
|---|--------|
| B1 | `MODE`: remove `auto` and `weekly`. Options `morning`, `end-of-day`. Default `morning` |
| B2 | Merge `LOOKBACK_DAYS` + `READ_DAYS` into one `DAYS` input (3, 7, 14, default 7) |
| B3 | Remove the `AS_OF_DATE` input |
| B4 | Remove the `FOCUS` input |
| B5 | `SHOW_COMMITMENTS` and `SHOW_WAITING_ON_YOU`: add descriptions that tell them apart (Commitments = things you or others promised; Waiting on you = mail that needs your reply) |
| B6 | Hide the agent's step and reasoning messages (item 5) |

B6 is a spike: open the V2 builder and find whether a main-text instruction or an Auto-mode setting suppresses the "Show reasoning" and "Show N steps" messages and the tool cards. The spec records the finding and the chosen mechanism after the spike. If nothing suppresses them, item 5 is reported as not possible in Auto mode and the rest ships.

The Builder Assistant wipes the dropdown defaults on every edit (seen twice in inputs-design.md). After every B-track edit, reset the defaults and the Required switches by hand, and confirm the published agent is untouched.

## 6. Deliverable: manual test checklist

A checklist file the user runs by hand, covering: both modes render and match; the live-board link in chat; concise email card; Meeting prep and Commitments laid out, no markdown; batch Ignore gives one approval; each input change behaves (morning/EOD only, DAYS drives the window, no AS_OF_DATE, no FOCUS, SHOW_ descriptions); and, if the spike passed, the processing messages are hidden.

## 7. Out of scope

Sub-agents (brief-builder, draft-writer, style-profiler, notes-keeper, meeting-prep) unless the Meeting-prep or Commitments data shape forces a change. The published agent. The schedule and per-user schedule question. Model and speed.

## 8. Open items settled later

- B6 spike result (the mechanism, or that it cannot be done).
- The exact fields A5 folds, confirmed on a real card.
- Whether removing weekly leaves any dead reference in the sub-agents.

## 9. Rollback

Each B-track edit is preceded by a named builder version. Track A is a branch. The cutover ran clean across many live chat and email tests, so `brief-render.zip` and `board-widget.zip` are removed from the repo on 2026-11-30. git history still holds them if a rollback is ever needed.

## 10. Track B result (2026-11-27, draft agent only, nothing published)

Applied in the Glean builder on the draft of "Outlook Action Board V2":
- Main text equals `specs/v2/stage-9.md` (hash 10e05f89, 198 lines, 964 characters left), checked after a reload.
- Run form: MODE morning or end-of-day (default morning), DAYS 3, 7, 14 (default 7), INCLUDE_CALENDAR, CREATE_DRAFTS (default no), the four SHOW_ fields, DELIVERY. LOOKBACK_DAYS, READ_DAYS, AS_OF_DATE and FOCUS are removed. All Required, all defaults set again by hand and checked after a reload. SHOW_COMMITMENTS and SHOW_WAITING_ON_YOU have the new descriptions.
- Skills: brief-ui, ignore-actions and triage-board uploaded from this repo (hashes matched), board-layout-v2 edited in place (weekly, FOCUS and board-widget text removed, now names brief-ui in chat mode), board-widget unlinked from the agent.
- Sub-agent brief-builder: instruction edited (brief-ui, email mode, weekly removed). It has no skill list of its own, so it relies on the skill of the main agent. Not run, so this is unproven.
- The published agent 0e07e22f839c4c4e9ccd7d8e0394b14a was not opened or changed. Nothing was published.

B6 finding (hide the processing messages): the builder has no setting for it. The Model tab only has reasoning mode and LLM, the Triggers tab has the inputs and schedule, and the more-options menu has Edit details, Insights, Usage, Duplicate, Export, Import, Verified, Disable and Delete. The "Show reasoning" and "Show N steps" lines and the tool cards are drawn by the Glean chat itself. The only lever left is the main text: a rule that the agent writes nothing in the chat before the board would remove its own narration, but not the collapsed step lines. That rule is not added and not tested. Item 5 is therefore only partly possible in Auto mode, to be confirmed with Glean.

Not run: a Preview run (the click was declined). The checklist in `redesign-24nov-test-checklist.md` section 2 onward is still open.

## 11. KPI tiles kept (2026-11-30)

Section 2 and 3 of this spec decided to remove the KPI tiles, but the build never dropped them: `components.py`'s `kpis()`, both renderers' tile markup, and `data_schema.md`'s tile documentation stayed in place through every redesign task, and the tiles have been live and working in both chat and email across this session's testing. Client reviewed the working agent and chose to keep them rather than remove now-working, already-tested code. Sections 2, 3 and the schema note above are corrected to say so. No further change needed.
