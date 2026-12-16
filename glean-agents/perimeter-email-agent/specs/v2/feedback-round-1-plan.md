# Feedback round 1 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Three small fixes: the Glean chat reply no longer shows the Gate, File and Files created summary, the commitment cards get the same hover as the other cards, and the brief email loses the "Open Glean" button.

**Architecture:** Tasks 1 and 2 are small changes in the brief-ui skill (CSS and the email page), tests first. Task 3 changes the agent instructions that tell the model to print the Gate and File lines, and finds out how to stop Glean from listing the working files as "Files created".

**Tech Stack:** Python 3 standard library in the skill brief-ui, unittest, Glean Agent Builder (V2 draft agent `9953ac0a90ab49c9b72298bfd3b89815`).

**Spec:** the user's feedback of 16 Dec 2026 (screenshot of the reply with the Gate line, the File line and "Files created: board.json, bodies.json, classified.json, gate_tries.json, reply_match_log.txt"). More feedback will follow, so these three go first.

## Global Constraints

- Deploy to the V2 draft allowed, never publish. Publishing needs the user's word and a release note the user reviews first.
- No em dash and no semicolon in skill text, instructions, release notes or docs.
- The gate still runs and still refuses a bad board. Only its printed summary leaves the chat reply.
- Commit only when the user says so.

## Review Focus

1. A hover on a commitment card must not hide the selected state: `.crow.sel` still shows after the hover rule is added.
2. A board with no `chatId` or an empty board: the email still shows "Open this run in Glean" only when the board is not empty.
3. Removing the two reply lines must not remove the gate itself: a refused board still stops the run.
4. The scheduled run and the manual run must behave the same, so check both for any "Files created" list.
5. Moved working files must still be found by the Ignore, Undo and Redo commands in a later chat turn.

---

### Task 1: Hover on commitment cards

**Files:**
- Modify: `skills/brief-ui/assets/chat.css`
- Test: `skills/brief-ui/tests/test_chat_mode.py`

**Interfaces:**
- Produces: `.crow.ccard` gets the card look (radius 16px, `var(--shadow)`, margin bottom 12px, the border and shadow transition) and the same hover as `.card:hover`: `border-color:var(--tc)` and a 3px ring of `color-mix(in srgb,var(--tc) 12%,transparent)` plus `var(--shadow)`.

- [ ] **Step 1: Write the failing test** `test_commitment_card_has_the_same_hover_as_a_card` in `CommitmentSelect`: read `chat.css`, assert it holds a `.crow.ccard:hover` rule with the same border colour and the same 12 percent ring as the `.card:hover` rule, and that the `.crow.sel` rule is still there after it.
- [ ] **Step 2: Run** `python3 -I -m unittest discover -s tests` in `skills/brief-ui`. Expected: the new test FAILS.
- [ ] **Step 3: Implement** the rule next to the existing `.crow.ccard` rule, and give `.crow.ccard` the card radius, shadow, bottom margin and transition.
- [ ] **Step 4: Run** the same command. Expected: all pass.

### Task 2: Remove "Open Glean" from the email

**Files:**
- Modify: `skills/brief-ui/scripts/email_ui.py`, `skills/brief-ui/scripts/components.py` (drop `GLEAN_HOME`)
- Test: `skills/brief-ui/tests/test_email_mode.py`

**Interfaces:**
- Produces: the email header holds one button, "Open this run in Glean" (`c['live_link']`), and no spacer. `components.GLEAN_HOME` no longer exists.

- [ ] **Step 1: Update the tests.** Replace `test_open_glean_button_points_to_the_main_screen_whatever_the_board_holds` with `test_the_email_has_no_open_glean_button` (assert `>Open Glean` is absent and the main screen address is absent). In `test_live_board_button_and_no_ignore_controls` change the counts: `>Open this run in Glean` 1, `app.glean.com` 1. In the empty board test keep both labels in the "gone" list.
- [ ] **Step 2: Run** the suite. Expected: the changed tests FAIL.
- [ ] **Step 3: Implement** by building `live` from the one button only, and delete `GLEAN_HOME`.
- [ ] **Step 4: Run** the suite. Expected: all pass. Run `grep -rn GLEAN_HOME skills` and expect no hit.

### Task 3: Take the summary out of the chat reply

**Files:**
- Modify: V2 draft main instructions (Step 9, the two sentences about the "Gate:" line and the "File: N links, M left out rows." line)
- Modify: `specs/v2/stage-9.md` only if it is the repo copy of those instructions (it holds the same sentences)

- [ ] **Step 1: Experiment on "Files created".** In the V2 draft Preview chat ask the agent to write one small file to `/home/user/output/probe_a.txt` and one to `/home/user/work/probe_b.txt`, then reply with one line. Expected result to record: which of the two Glean lists as "Files created". Delete both probes afterwards.
- [ ] **Step 2: Remove the two reply lines.** Edit the instructions so the final reply keeps only what the user needs, the sentence that the board is open and the brief was emailed. The gate still runs. Note the character count change.
- [ ] **Step 3: Decide from the experiment.**
  - If only `/home/user/output` files are listed: move the working files (`board.json`, `bodies.json`, `classified.json`, `gate_tries.json`, `reply_match_log.txt`, `redo.json`, `run_started`) to `/home/user/work`, leaving only the board page in the output folder. This touches the path constants in `triage.py`, `board_gate.py`, `resolve.py`, `components.py`, `ignore_filter.py`, the skill texts and the main instructions, so it becomes its own plan with tests, and it is flagged to the user before starting.
  - If every file is listed whatever the folder: record it and leave the chips, they are platform output.
- [ ] **Step 4: Check in Preview** (DAYS 3, drafts off): the reply shows no Gate or File line, the board still draws, and a deliberately refused board still stops. Expected: gate refusal text still appears in the "Ran commands" step, not in the reply.

### Task 4: Deploy and check (V2 draft, no publish)

- [ ] **Step 1:** Deploy `chat.css`, `email_ui.py`, `components.py` to both brief-ui copies (main agent and Email Brief), one file per Save, check each after reopening, Done on the sub-agent dialog.
- [ ] **Step 2:** Preview run. Expected: the commitment cards lift and outline on hover like the other cards, and the emailed brief holds only "Open this run in Glean".
- [ ] **Step 3:** Record in `specs/v2/post-demo-changes-plan.md`. Draft a release note for the user to review. Do not publish.
