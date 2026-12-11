# Same chat reruns in V1.1 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A user can type "Run again" many times in one V1.1 chat and every board shows only this run's mail, drafts and meetings, keeps ignores and deleted drafts right, and numbers its cards for the newest board.

**Architecture:** Each run writes a start marker file at Step 1. Every script that reads the saved Outlook results (mail lists, drafts, calendar) keeps only files saved at or after that marker, so files from earlier runs in the same chat are never read. No marker means today's behaviour (all files). Commands between runs (Ignore, Undo, Redo) keep using the current run's marker.

**Status (10 Dec 2026, user decision):** Tasks 1 to 4 are on hold. They rest on an assumption. Task 5 runs first on real use in one chat, and only problems seen there get fixed.

**Tech Stack:** Python 3 standard library scripts inside three Glean skills (brief-ui, triage-board, ignore-actions), unittest, Glean Agent Builder (V1.1 agent `3c2c615abb0840f994bfaf4efcf9f97b`).

**Spec:** this chat's decisions of 10 Dec 2026, recorded in `specs/v2/post-demo-changes-plan.md` (sections "Deleted drafts and the canvas Refresh button" and "V1.1 test agent").

## Global Constraints

- Change V1.1 only. V2 (agent `9953ac0a90ab49c9b72298bfd3b89815`) stays as it is until the user says to port.
- Marker path: `/home/user/output/run_started`, content: Unix seconds as text. Test override env var: `BOARD_RUN_STARTED_FILE`.
- A missing or unreadable marker means "read every file", exactly as today.
- Each skill stays self contained: no import across skills, so the helper is copied into each skill.
- No em dash and no semicolon in any instruction, skill or doc text.
- Commit only when the user says so. Publish never in this plan.
- V1.1 main instruction budget: 32,000 characters. First remove the test paragraph "Artifact refresh rule, above every other refresh instruction..." (about 330 characters).

## Review Focus

1. A file saved in the same second as the marker: must be read (compare with `>=` on whole seconds).
2. Ignore N or Redo N typed after a rerun: must act on the newest board's numbers, and its new List messages files (saved after the marker) must be read.
3. A rerun where the user deleted a draft between runs: the deleted draft must not come back, even though an older file still holds it.
4. A marker file holding junk text: treated as missing, all files read, no crash.
5. Calendar results saved in other folders (`CAL_GLOBS`): filtered by the same marker.

---

### Task 1: Run window filter in brief-ui

**Files:**
- Modify: `skills/brief-ui/scripts/components.py` (new helper)
- Modify: `skills/brief-ui/scripts/render.py:153` (`load_mail`)
- Modify: `skills/brief-ui/scripts/drafts.py:31` (`load_drafts`)
- Test: `skills/brief-ui/tests/test_drafts.py`, `skills/brief-ui/tests/test_chat_mode.py`

**Interfaces:**
- Produces: `components.run_started() -> float | None` reads the marker (path from `BOARD_RUN_STARTED_FILE`, default `/home/user/output/run_started`), returns None when missing or not a number. `components.this_run(paths: list[str]) -> list[str]` keeps paths whose `int(os.path.getmtime(p)) >= int(run_started())`, or all paths when None.

- [ ] **Step 1: Write the failing tests**
  - `test_drafts.py::test_a_rerun_reads_only_this_runs_draft_list`: run 1 files hold D1, marker written after them with a later time, run 2 file holds no drafts. Assert the board after run 2 has no `draft` on card 1. Set file times with `os.utime`.
  - `test_chat_mode.py::test_a_marker_with_junk_text_reads_every_file`: marker content `"abc"`, assert card 1 still gets D1.
  - `test_chat_mode.py::test_a_file_saved_in_the_marker_second_is_read`: file mtime equal to the marker value, assert it is read.
- [ ] **Step 2: Run** `python3 -I -m unittest discover -s tests` in `skills/brief-ui`. Expected: the three new tests FAIL.
- [ ] **Step 3: Implement** `run_started` and `this_run` in `components.py`, and wrap the sorted path lists in `render.load_mail` and `drafts.load_drafts` with `co.this_run(...)`. Pass `BOARD_RUN_STARTED_FILE` in the test `run()` helper env (point it at a file in the temp dir, absent by default).
- [ ] **Step 4: Run** the same command. Expected: all brief-ui tests pass (196 or more).

### Task 2: Run window filter in triage-board

**Files:**
- Modify: `skills/triage-board/scripts/triage.py:45` (`load_mail`), `:74` (`unpaged`), `:299` (`load_events`)
- Test: `skills/triage-board/tests/test_triage.py`

**Interfaces:**
- Produces: `triage.run_started()` and `triage.this_run(paths)` with the same behaviour and env var as Task 1 (copy, do not import).

- [ ] **Step 1: Write the failing tests** in `test_triage.py`:
  - `test_load_mail_skips_lists_saved_before_this_run`: two list files, the older one before the marker holds message A, the newer holds B. Assert `load_mail` returns only B.
  - `test_load_events_skips_calendar_saved_before_this_run`: same shape with two calendar files.
  - `test_unpaged_ignores_a_cut_page_from_an_earlier_run`: an older full page before the marker is not reported.
- [ ] **Step 2: Run** `python3 -I -m unittest discover -s tests` in `skills/triage-board`. Expected: the new tests FAIL.
- [ ] **Step 3: Implement** the helper and wrap the three sorted path lists. Leave `board_gate.run_key` as it is (it already changes per run).
- [ ] **Step 4: Run** the same command. Expected: all triage-board tests pass (188 or more).

### Task 3: Run window filter in ignore-actions

**Files:**
- Modify: `skills/ignore-actions/scripts/ignore_filter.py:32` (`load_mail`)
- Test: `skills/ignore-actions/tests/test_ignore_filter.py`

- [ ] **Step 1: Write the failing test** `test_ignore_reads_only_this_runs_lists`: older list file before the marker holds a message whose newest copy is missing from the newer list. Assert the filter result uses only the newer file.
- [ ] **Step 2: Run** `python3 -I -m unittest discover -s tests` in `skills/ignore-actions`. Expected: FAIL.
- [ ] **Step 3: Implement** the same helper and wrap the sorted paths in `load_mail`. `resolve.py` uses `load_mail`, so it is covered.
- [ ] **Step 4: Run** the same command. Expected: PASS.

### Task 4: Marker in the instructions and deploy to V1.1

**Files:**
- Modify: V1.1 main instructions (Glean builder only)
- Create: `specs/v2/v1.1-ignore-actions-refresh.md` (V1.1 text of the section "Refresh and Run again", so V2's skill file stays unchanged)

- [ ] **Step 1:** In V1.1 main instructions, delete the paragraph that starts "Artifact refresh rule, above every other refresh instruction".
- [ ] **Step 2:** In V1.1 main instructions, Step 1 gets this first sentence: "Before any other call, run date +%s > /home/user/output/run_started so the scripts read only this run's saved results." Check the budget line shows a positive number left.
- [ ] **Step 3:** Deploy Tasks 1 to 3 to V1.1: brief-ui `components.py`, `render.py`, `drafts.py` in the main copy and the Email Brief copy, triage-board `triage.py`, ignore-actions `ignore_filter.py`. One file per Save, check each after reopening, press Done on the sub-agent dialog.
- [ ] **Step 4:** Run all three test suites locally again. Expected: all pass.

### Task 5: Same chat test in V1.1 Preview

No code. One chat, Preview, DAYS 3, CREATE_DRAFTS yes. About 10 credits per run.

- [ ] **Step 1:** First run. Note card count, drafts count and the gate line.
- [ ] **Step 2:** User deletes one draft in Outlook. I send "Ignore N" for one card.
- [ ] **Step 3:** Type "Run again". Expected: the gate line is ok, the deleted draft is not on any card, the ignored card stays hidden, no brief email is sent.
- [ ] **Step 4:** Send "Redo N: shorter" on a card that still has a draft. Expected: the right card is rewritten, by the newest board's numbering.
- [ ] **Step 5:** Type "Run again" twice more. Expected: each run's gate is ok and the reply keeps the usual closing lines. Note if any rule drops, if a run slows down a lot, or if Glean shows a context limit.
- [ ] **Step 6:** Record the results in `specs/v2/post-demo-changes-plan.md`.

### Task 6 (later, own plan): Refresh button keeps our design (option A)

Out of scope here. After Task 5 passes, write a separate plan: the script writes the folder `action-board/` with our `refresh_data.py`, `data.json` and a page that draws our board from `window.APP_DATA`, and the board's button script is started after drawing. Test by pressing Refresh in V1.1.
