# Ignore for commitments and a second brief button Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The client can ignore a commitment row like any other card (hide for good, Undo), and the brief email has two buttons: Open this run in Glean (today's chat link) and Open Glean (the Glean main screen).

**Architecture:** Commitment rows join the board numbering after the cards, so "Ignore N" and the checkbox flow work unchanged. The Outlook category `Brief: Ignored` goes on the newest message of the commitment's conversation, and the ignore filter hides commitment rows whose conversation is hidden, exactly as it does for cards. The email gets a second button that points to the Glean home address.

**Tech Stack:** Python 3 standard library in the skills brief-ui and ignore-actions, unittest, Glean Agent Builder. Work in the V2 draft agent (`9953ac0a90ab49c9b72298bfd3b89815`), deploy yes, publish no. V1.1 is parked.

**Spec:** the client mail of 10 Dec 2026 (points on ignoring commitments and the link) and the user's decisions of 11 Dec: commitments ignore works like the other tiles, two buttons, "Open in chat" stays. Context in `specs/v2/post-demo-changes-plan.md`.

## Global Constraints

- Deploy to the V2 draft is allowed. Never publish: publishing needs the user's word and a release note the user reviews first.
- No em dash and no semicolon in skill text, release notes or docs.
- Ignore marker is the Outlook category named exactly `Brief: Ignored`. Only chat commands may write it, never a scheduled run.
- Commitment rows carry `cid` and `link` already (the gate refuses a row without them).
- Glean main screen address: `https://app.glean.com/?qe=https%3A%2F%2Fperimeterhealthcare-be.glean.com`.
- Commit only when the user says so.

## Review Focus

1. Ignoring a card whose conversation also holds a commitment: the commitment row must hide too, and Undo must bring both back.
2. Commitment numbers after a card is ignored: the numbers shift, and "Ignore N" must act on the numbering the user sees.
3. A commitment row with no `cid`: must not crash, it stays visible with no Ignore button.
4. A scheduled run: must filter hidden commitments but never write a category.
5. Email mode: no checkbox and no script, only the two buttons.

---

### Task 1: Number and ignore commitment rows in brief-ui

**Files:**
- Modify: `skills/brief-ui/scripts/render.py` (`numbered`, `apply_ignore`, `apply_undo`, `ignored_rows`, `hidden_count`)
- Test: `skills/brief-ui/tests/test_batch_ignore.py`

**Interfaces:**
- Produces: `numbered(data)` yields `(n, key, i, row)` where key is one of the card section keys or `'commitments.mine'` and `'commitments.others'`, numbered after the last card in the order mine then others. `apply_ignore` and `apply_undo` accept those keys. An ignored row's `cards` entry keeps `section` as that key.

- [ ] **Step 1: Write the failing tests** in `test_batch_ignore.py`:
  - `test_a_commitment_row_is_numbered_after_the_cards`
  - `test_ignore_takes_a_commitment_out_and_undo_puts_it_back_in_place`: board with 2 cards and 2 commitments, ignore the number of the first commitment, assert it left `commitments.mine`, appears in `ignored`, `hidden` rose by 1, then undo and assert the board equals the original.
  - `test_a_commitment_without_cid_is_numbered_but_flagged_no_ignore` (row has no `cid`, `numbered` still counts it so numbers stay stable).
- [ ] **Step 2: Run** `python3 -I -m unittest discover -s tests` in `skills/brief-ui`. Expected: the three tests FAIL.
- [ ] **Step 3: Implement** the key split in `numbered`, and make delete and insert in `apply_ignore` and `apply_undo` work for `commitments.*` keys (the list sits at `data['commitments'][kind]`).
- [ ] **Step 4: Run** the same command. Expected: all pass.

### Task 2: Chat board shows Select and Ignore on commitment rows

**Files:**
- Modify: `skills/brief-ui/scripts/chat_ui.py` (`commit_html`), `skills/brief-ui/scripts/render.py` (pass numbers to the rows), `skills/brief-ui/assets/chat.js` (if the picker needs to count commitment boxes)
- Test: `skills/brief-ui/tests/test_chat_mode.py`, `skills/brief-ui/tests/test_email_mode.py`

**Interfaces:**
- Consumes: the numbers from Task 1.
- Produces: each commitment row in chat mode shows `class="pick"` checkbox and an Ignore button with `data-n`, the same markup as a card. Email mode is unchanged.

- [ ] **Step 1: Write the failing tests:**
  - `test_chat_commitment_row_has_a_select_box_and_an_ignore_button` (assert `data-n` equals the Task 1 number).
  - `test_email_commitment_row_has_no_checkbox_and_no_script`.
  - `test_ignored_grid_lists_an_ignored_commitment_with_undo`.
- [ ] **Step 2: Run** the suite. Expected: the new tests FAIL.
- [ ] **Step 3: Implement** the markup in `commit_html` using the card helper for the Select and Ignore controls, and the "Ignore selected" bar counts them (check `chat.js` picker code, change only if it filters by section).
- [ ] **Step 4: Run** the suite. Expected: all pass.

### Task 3: Filter and resolve commitments in ignore-actions

**Files:**
- Modify: `skills/ignore-actions/scripts/resolve.py` (`numbered`, `conversation`), `skills/ignore-actions/scripts/ignore_filter.py` (nothing if hidden already holds conversation ids)
- Modify: `skills/ignore-actions/SKILL.md`
- Test: `skills/ignore-actions/tests/test_resolve.py`, `skills/ignore-actions/tests/test_ignore_filter.py`

**Interfaces:**
- Consumes: board numbering from Task 1 (`KEYS` extended with the commitment lists, same order).
- Produces: `resolve.py N` finds the commitment row by number and returns its conversation like a card.

- [ ] **Step 1: Write the failing tests:** `test_resolve_finds_a_commitment_by_its_number`, `test_a_card_number_still_resolves_after_commitments_exist` (numbers of cards do not move).
- [ ] **Step 2: Run** `python3 -I -m unittest discover -s tests` in `skills/ignore-actions`. Expected: FAIL.
- [ ] **Step 3: Implement** the extended `numbered` in `resolve.py` (rows from `board['commitments']['mine']` then `['others']`, dicts only).
- [ ] **Step 4: Edit `SKILL.md`:** replace "Commitments and Meeting prep are not filtered" with "Commitments are filtered the same way as cards. Meeting prep is not." Add a line to the Filter step: remove every commitment row whose conversationId is in hidden, and add their count to N. State that the key message of a commitment is the newest message of its conversation, inbox or sent.
- [ ] **Step 5: Run** the suite. Expected: all pass. Check no em dash or semicolon in the file.

### Task 4: Two buttons in the email

**Files:**
- Modify: `skills/brief-ui/scripts/components.py` (`GLEAN_HOME` constant), `skills/brief-ui/scripts/email_ui.py`, `skills/brief-ui/scripts/render.py` (`live_link` stays)
- Test: `skills/brief-ui/tests/test_email_mode.py`

**Interfaces:**
- Produces: `components.GLEAN_HOME = 'https://app.glean.com/?qe=https%3A%2F%2Fperimeterhealthcare-be.glean.com'`. The email shows two buttons: "Open this run in Glean" (`c['live_link']`, today's behaviour with the agent-page fallback) and "Open Glean" (`GLEAN_HOME`).

- [ ] **Step 1: Write the failing tests:** `test_the_email_has_two_glean_buttons` (both labels, both addresses), `test_open_glean_button_points_to_the_main_screen_even_without_a_chat_id`, update the tests that assert the old label "Glean Agent".
- [ ] **Step 2: Run** the suite. Expected: FAIL.
- [ ] **Step 3: Implement** the second `button(...)` call in `email_ui.py` next to the existing one.
- [ ] **Step 4: Run** the suite. Expected: all pass.

### Task 5: Deploy to the V2 draft (not publish) and test in Preview

No code. Both brief-ui copies (main agent and Email Brief), ignore-actions, and the main instruction line if it names commitments. One file per Save, check each after reopening, Done on the sub-agent dialog.

- [ ] **Step 1:** Fresh V1.1 Preview run, DAYS 3, drafts off. Expected: gate ok, board with commitment rows showing Select and Ignore.
- [ ] **Step 2:** Send "Ignore N" for one commitment. Expected: the row leaves the board, the ignored grid lists it, Outlook shows the category on that conversation's newest message.
- [ ] **Step 3:** "Run again". Expected: the commitment stays hidden.
- [ ] **Step 4:** "Undo N". Expected: the row returns.
- [ ] **Step 5:** Read the emailed brief in Outlook web. Expected: both buttons, and the commitment ignore does not appear in the email board if ignored.
- [ ] **Step 6:** Record in `specs/v2/post-demo-changes-plan.md`.
- [ ] **Step 7:** Draft the release note for the user to review. Publish only on the user's word.

### Task 6: Check the "open the agent" email (needs a Glean sign-in)

No code. Read only.

- [ ] **Step 1:** Open the V2 agent page schedule menu and the user's Glean notification settings. Note any option that sends an email with an agent link after a scheduled run.
- [ ] **Step 2:** Search the user's Outlook for Glean emails with an agent link (sender and subject).
- [ ] **Step 3:** Report to the user for review: who sends it, whether a setting turns it off, otherwise add it to the support ticket.

### Task 7: Mail to the client (user sends)

The draft is in `specs/v2/client-mail-schedule-check.md`. It asks for the run history, the two email timestamps, the schedule time zone, and whether the missing 8 AM brief shows "Brief not delivered." in the scheduled run's chat.

- [ ] **Step 1:** The user reviews and sends it.
- [ ] **Step 2:** When the answer arrives, decide the fix for duplicate runs and the missing brief.
