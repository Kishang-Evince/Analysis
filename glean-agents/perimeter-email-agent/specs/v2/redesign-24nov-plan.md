# Outlook Action Board V2 redesign Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Merge the two render skills into one two-mode renderer so the chat board and the emailed brief share one UI, cut the run-form inputs, lay out Meeting prep and Commitments in chat, and batch chat Ignore.

**Architecture:** One new skill `skills/brief-ui` holds the single component layer (ported from `brief-render`) and a `render.py` with `--mode email|chat`. Email mode wraps the shared cards in the current email-safe table shell. Chat mode wraps the same cards in the canvas page with Ignore/Undo buttons, multi-select, and the live-board link. The email renderer is canonical and already designs Meeting prep and Commitments, so chat inherits that layout instead of its raw-markdown output. `brief-render` and `board-widget` stay in place until the cutover task passes.

**Tech Stack:** Python 3 (stdlib only), HTML fragments in `assets/`, `unittest` driving the script through `subprocess` with `python3 -I`. Oracle for the email layout: `test-mailer/brief-render.mjs`.

**Spec:** `specs/v2/redesign-24nov-spec.md`

## Global Constraints

- No em dash and no semicolon in any agent-facing text, HTML copy, or skill instruction.
- Email mode output contains no `<script>`, `<iframe>`, `<form>`, `<button>`.
- No KPI tiles in either mode. The canonical visual is the current email template.
- Scripts are run with `python3 -I`. Tests go through the CLI by `subprocess`, matching the existing test files.
- The live-board link keeps the existing draft-agent id and its `shortcut:` comment (`render_brief.py:16`). Do not repoint it to the published agent in this plan.
- `brief-render` and `board-widget` are retired only in Task 8, after the cutover check passes.

## Review Focus

- Empty chat board (no cards, no commitments, no meetings): renders the empty note, shows no live-board link, no tiles. Test in Task 3.
- Meeting or commitment value holding `<`, `&`, `**`, or a leading `- `: escaped once, no raw markdown marks in output. Test in Task 6.
- `Ignore 2,5,7` with a number out of range or repeated: the in-range distinct cards are removed, the bad one is reported, board.json is rewritten once. Test in Task 4.
- Single `DAYS` value drives both the query window and the read cutoff at the boundaries (DAYS=3 and DAYS=14). Test in Task 7.
- Undo after a batch ignore: the "Ignored this session" list and numbering stay correct. Test in Task 3.

---

### Task 1: Shared component layer

**Files:**
- Create: `skills/brief-ui/scripts/components.py`
- Create: `skills/brief-ui/assets/` (copy the fragments the components use from `skills/brief-render/assets/`, minus `kpi-*.html`)
- Test: `skills/brief-ui/tests/test_components.py`

**Interfaces:**
- Consumes: nothing (first task).
- Produces:
  - `esc(value) -> str`, `fragment(name) -> str`, `fill(name, vars: dict) -> str` (ported verbatim from `render_brief.py`).
  - `inbound_card(c: dict, rank: int) -> str`, `waiting_card(c: dict, rank: int) -> str`.
  - `section(key: str, title: str, count: int, cards_html: list[str]) -> str`.
  - `commitments(lists: dict) -> str` (keys `mine`, `others`), `meetings(m: dict) -> str` (keys `summarized`, `unsummarized`).
  - `summary_line(text: str) -> str`, `header(mode: str, as_of: str) -> str`, `live_link() -> str`.
  - `check(data: dict) -> (lists, commit_rows, meet, notes)` validator ported from `render_brief.py`, with `mode` restricted to `morning`/`end-of-day` (no `weekly`).

- [ ] **Step 1: Write the failing test** — `test_components.py` asserting: `inbound_card(card(), 1)` contains the person, subject, and ask; `commitments({'mine':[...],'others':[...]})` emits the `commit-list` fragment markup (not plain `<p>`); `meetings({'summarized':[{...}],'unsummarized':[]})` emits the `meeting-card` fragment; `live_link()` contains the LIVE_LINK URL; no function emits a `kpi` class.

- [ ] **Step 2: Run test to verify it fails** — Run: `python3 -m pytest skills/brief-ui/tests/test_components.py -v` (or `python3 -m unittest`). Expected: FAIL, module `components` not found.

- [ ] **Step 3: Implement `components.py`** by porting the fragment loader, `esc`, card builders, `section`, `commitments`, `meetings`, `summary_line`, `header`, `live_link`, and `check` from `skills/brief-render/scripts/render_brief.py`. Drop every tile code path. Copy only the fragments these use into `skills/brief-ui/assets/`.

- [ ] **Step 4: Run test to verify it passes** — Expected: PASS.

- [ ] **Step 5: Commit** — `feat(brief-ui): shared component layer for the unified renderer`.

---

### Task 2: Email mode

**Files:**
- Create: `skills/brief-ui/scripts/render.py`
- Create: `skills/brief-ui/assets/shell.html` (copy from `brief-render/assets/shell.html`)
- Test: `skills/brief-ui/tests/test_email_mode.py`

**Interfaces:**
- Consumes: Task 1 components.
- Produces: CLI `python3 render.py <board.json> <out.html> --mode email`. Writes the email-safe body, prints the one-line JSON summary (`mode`, `cards`, `sections`, `commitment_rows`, `meeting_cards`), exits 0. Structural error prints `error: <path>: <message>` to stderr, exits 2.

- [ ] **Step 1: Write the failing test** — adapt the card/waiting/board helpers from `skills/brief-render/tests/test_render_brief.py`. Assert on a non-empty morning board: output has no `<script>`, `<iframe>`, `<form>`, `<button>`; has no `class="kpi"`; contains the live-board link; renders the Commitments and Meeting prep sections through the shared fragments; the summary JSON `cards` equals the sum of section cards.

- [ ] **Step 2: Run test to verify it fails** — Expected: FAIL, `render.py` missing.

- [ ] **Step 3: Implement `render.py` email mode** — parse `--mode`, call the Task 1 components, wrap the body in `shell.html`, append `live_link()` on a non-empty morning or end-of-day board, print the summary JSON. Reuse the escaping and summary logic shape from `render_brief.py` minus tiles and weekly.

- [ ] **Step 4: Run test to verify it passes** — Expected: PASS.

- [ ] **Step 5: Commit** — `feat(brief-ui): email mode`.

---

### Task 3: Chat mode with Ignore/Undo and live link

**Files:**
- Modify: `skills/brief-ui/scripts/render.py`
- Test: `skills/brief-ui/tests/test_chat_mode.py`

**Interfaces:**
- Consumes: Task 1 components, Task 2 `render.py`.
- Produces: `--mode chat` writes the canvas page (the `board-widget` CSS, the `GleanBridge.postMessage` buttons) using the shared cards, plus a checkbox per card, an "Ignore selected" control, and the live-board link in the header. `--ignore N[,N]` / `--undo N` rewrite `board.json` and keep the "Ignored this session" list and the "Ignored items hidden: N" note. The buttons send only `Ignore N` or `Undo N` (and `Ignore N,N,N` for the multi-select), nothing else.

- [ ] **Step 1: Write the failing test** — assert on a chat render: each card has an Ignore button whose message is `Ignore <n>`; the header contains the live-board link; Commitments and Meeting prep render through the shared `commit-list`/`meeting-card` fragments (not `<p>` per line); output has no `class="kpi"`. Then `--ignore 2` on a 3-card board rewrites `board.json` to 2 cards, renumbered, with the hidden note; `--undo 1` restores it. Empty board: renders the empty note, no live-board link.

- [ ] **Step 2: Run test to verify it fails** — Expected: FAIL, chat mode not implemented.

- [ ] **Step 3: Implement chat mode** — port the canvas CSS, button HTML, and the `--ignore`/`--undo` board.json rewrite from `skills/board-widget/scripts/render_widget.py`, but build the card bodies, Commitments, and Meeting prep from the Task 1 components. Add the multi-select checkboxes and an "Ignore selected" control that posts `Ignore ` + the comma-joined selected card numbers. Drop `kpi_html`.

- [ ] **Step 4: Run test to verify it passes** — Expected: PASS.

- [ ] **Step 5: Commit** — `feat(brief-ui): chat mode with buttons, multi-select and live link`.

---

### Task 4: Batch Ignore grammar for distinct cards

**Files:**
- Modify: `skills/brief-ui/scripts/render.py` (the `--ignore` card resolver)
- Modify: `skills/ignore-actions/SKILL.md`
- Test: `skills/brief-ui/tests/test_batch_ignore.py`

**Interfaces:**
- Consumes: Task 3 `--ignore N[,N]`.
- Produces: `--ignore` accepts a comma list of **distinct** card numbers (today the list is only duplicates of one item), removes each, renumbers once, rewrites `board.json` once. The skill grammar `Ignore N` becomes `Ignore N[,N...]`: resolve every listed card to its messages, collect all the Update calls, issue them in one step for one approval, re-render once.

- [ ] **Step 1: Write the failing test** — `--ignore 2,5,7` on a 7-card board leaves 4 cards, renumbered `1..4`, `board.json` rewritten once, the hidden note count raised by 3. `--ignore 2,99` removes card 2, reports `99` out of range on stderr, still rewrites once. `--ignore 3,3` removes card 3 once.

- [ ] **Step 2: Run test to verify it fails** — Expected: FAIL, distinct-list or out-of-range handling missing.

- [ ] **Step 3: Implement** — in `render.py`, dedupe and range-check the `--ignore` list, remove all valid cards before renumbering. In `ignore-actions/SKILL.md`, change the command grammar to `Ignore N[,N...]` for distinct cards and the reply/approval wording to the single-step batch (keep the no-em-dash, no-semicolon rule).

- [ ] **Step 4: Run test to verify it passes** — Expected: PASS.

- [ ] **Step 5: Commit** — `feat(brief-ui): batch ignore of distinct cards in one approval`.

---

### Task 5: Concise email card meta

**Files:**
- Modify: `skills/brief-ui/assets/card-inbound.html`
- Modify: `skills/brief-ui/scripts/components.py` (`inbound_card`)
- Test: `skills/brief-ui/tests/test_concise_card.py`

**Interfaces:**
- Consumes: Task 1 `inbound_card`.
- Produces: the inbound card folds `original`, `latest`, `more`, and `also` into one meta line instead of four key-value rows. Fields that are empty are left out of the line.

- [ ] **Step 1: Write the failing test** — a card with `original`, `latest`, `more`, `also` set renders one meta line containing all four values and no longer renders the separate `Original ask` / `Latest update` / `More asks` / `Also waiting on` kv rows. A card with only `latest` set renders the line with just that value.

- [ ] **Step 2: Run test to verify it fails** — Expected: FAIL, card still has the four rows.

- [ ] **Step 3: Implement** — replace the `Original ask`/`Latest update` row pair and `MORE_ROW`/`ALSO_ROW` in `card-inbound.html` with one meta line fragment, and build that line in `inbound_card`, skipping empty fields. Shared card, so chat (Task 3) inherits the concise layout.

- [ ] **Step 4: Run test to verify it passes** — Expected: PASS.

- [ ] **Step 5: Commit** — `feat(brief-ui): fold card meta into one line`.

---

### Task 6: Meeting prep and Commitments parity in chat

**Files:**
- Test: `skills/brief-ui/tests/test_sections_parity.py`
- Modify: `skills/brief-ui/scripts/components.py` only if the parity test exposes a gap.

**Interfaces:**
- Consumes: Task 1 `meetings`/`commitments`, Task 3 chat mode.
- Produces: no new interface. This task pins the client ask that chat Meeting prep and Commitments are laid out, not raw markdown.

- [ ] **Step 1: Write the failing test** — render a chat board whose meeting line is `Weekly sync, 10am` with prep notes `- open point one` and whose commitment is `**Ship** the deck`. Assert the output contains no literal `**` and no line that is a bare `- ` list item, and that the meeting title and time appear in the `meeting-card` fragment structure. Same assertions for email mode.

- [ ] **Step 2: Run test to verify it fails or passes** — Expected: PASS if Task 3 already routes both sections through the shared fragments; FAIL if any raw `<p>`/markdown path remains.

- [ ] **Step 3: Fix only if it failed** — route the remaining section through the shared fragment. If it passed, add no code (the test is the regression guard).

- [ ] **Step 4: Run test to verify it passes** — Expected: PASS.

- [ ] **Step 5: Commit** — `test(brief-ui): lock meeting and commitment layout parity`.

---

### Task 7: Remove weekly, AS_OF_DATE, FOCUS from the repo renderer and layout

**Files:**
- Modify: `skills/brief-ui/scripts/components.py`, `skills/brief-ui/scripts/render.py` (reject `weekly`, `asOf` defaults to today)
- Modify: `skills/triage-board/scripts/triage.py` (remove weekly branches, remove FOCUS)
- Modify: `specs/v2/stage-1.md` (the agent main-text source: MODE morning/EOD only, single `DAYS` input, no AS_OF_DATE, no FOCUS, SHOW_ descriptions, remove the weekly branches in Steps 8E/8F/9/10)
- Modify: `skills/triage-board/SKILL.md`, `prompts/instruction.md` (mirror the input changes)
- Test: `skills/brief-ui/tests/test_inputs.py`, extend `skills/triage-board/tests/test_triage.py`

**Interfaces:**
- Consumes: Task 1 `check`.
- Produces: `check` rejects `mode: weekly` with a structural error; a board with no `asOf` renders today's date; `triage.py` has no `weekly` or `FOCUS` path. `DAYS` (3/7/14, default 7) is the one value for both the query window and the read cutoff, documented in `stage-1.md` and `triage-board/SKILL.md`.

- [ ] **Step 1: Write the failing test** — `check({... 'mode':'weekly'})` raises `StructuralError`; a board without `asOf` renders the current date in the header; `triage.py` no longer references `weekly` or `FOCUS` (assert by importing and by a source grep in the test). Add a `DAYS` boundary case to `test_triage.py` proving one value sets both the query window and the read cutoff at DAYS=3 and DAYS=14.

- [ ] **Step 2: Run test to verify it fails** — Expected: FAIL, weekly/FOCUS still present.

- [ ] **Step 3: Implement** — remove the weekly mode and WEEK_LISTS handling, default `asOf` to today, strip FOCUS from `triage.py` and its SKILL, collapse `LOOKBACK_DAYS`+`READ_DAYS` to `DAYS` in `stage-1.md`, `prompts/instruction.md` and the SKILL, remove the weekly branches in `stage-1.md` Steps 8E/8F/9/10, and add the distinguishing `SHOW_COMMITMENTS` / `SHOW_WAITING_ON_YOU` descriptions. Keep the no-em-dash, no-semicolon rule.

- [ ] **Step 4: Run test to verify it passes** — Expected: PASS. Run the full `triage-board` suite.

- [ ] **Step 5: Commit** — `feat: single DAYS input, drop weekly, AS_OF_DATE and FOCUS`.

---

### Task 8: Cutover and retire the old skills

**Files:**
- Modify: `skills/build_zip.py` (accept `brief-ui`)
- Modify: `specs/v2/stage-1.md` (Step 9 draw and the ignore re-render point at `brief-ui`), `prompts/instruction.md` if it names the old skills
- Modify: `test-mailer/` only if it references the old skill entry points
- Create: `skills/brief-ui/SKILL.md` (merged two-mode instruction)
- Delete: `skills/brief-render/`, `skills/board-widget/` (and their zips) after the check
- Test: `skills/brief-ui/tests/test_cutover.py`

**Interfaces:**
- Consumes: Tasks 1-7.
- Produces: `python3 skills/build_zip.py brief-ui` writes `skills/brief-ui.zip`. No live skill instruction references `brief-render` or `board-widget`.

- [ ] **Step 1: Write the failing test** — `build_zip.py brief-ui` produces a zip with `SKILL.md` at the root and no `tests/`. A source grep over `specs/v2/stage-1.md`, `prompts/` and `skills/*/SKILL.md` finds no remaining `brief-render` or `board-widget` reference.

- [ ] **Step 2: Run test to verify it fails** — Expected: FAIL, references remain and brief-ui has no SKILL.md yet.

- [ ] **Step 3: Implement** — write `skills/brief-ui/SKILL.md` (the merged, two-mode instruction), repoint `stage-1.md` Step 9 and the ignore re-render to `brief-ui`, run `build_zip.py brief-ui`, then remove `brief-render` and `board-widget` and their zips.

- [ ] **Step 4: Run test to verify it passes, then run every skill suite** — Expected: PASS, and `python3 -m pytest skills` green.

- [ ] **Step 5: Commit** — `feat: cut over to brief-ui and retire brief-render and board-widget`.

---

## Track B: Glean builder (manual, no repo tests)

Applied in the Agent Builder by the user signed in, on the draft agent `9953ac0a90ab49c9b72298bfd3b89815`. The published agent is not touched. After every edit, reset the dropdown defaults and the Required switches by hand (the Builder Assistant wipes them).

- [ ] **B1** `MODE`: options `morning`, `end-of-day` only. Remove `auto` and `weekly`. Default `morning`.
- [ ] **B2** Merge `LOOKBACK_DAYS` + `READ_DAYS` into one `DAYS` input (3, 7, 14, default 7).
- [ ] **B3** Remove the `AS_OF_DATE` input.
- [ ] **B4** Remove the `FOCUS` input.
- [ ] **B5** `SHOW_COMMITMENTS` and `SHOW_WAITING_ON_YOU`: add the distinguishing descriptions.
- [ ] **B6 (spike)** Find whether a main-text instruction or an Auto-mode setting hides the "Show reasoning" / "Show N steps" messages and the tool cards. Record the finding and the chosen mechanism in the spec. If nothing suppresses them, report item 5 as not possible in Auto mode.

## Deliverable: manual test checklist

- [ ] Write `specs/v2/redesign-24nov-test-checklist.md`: a by-hand checklist covering both modes render and match, the chat live-board link, the concise email card, Meeting prep and Commitments laid out with no markdown, batch Ignore giving one approval, each input change (morning/EOD only, DAYS drives the window, no AS_OF_DATE, no FOCUS, the SHOW_ descriptions), and, if the B6 spike passed, the processing messages hidden.
