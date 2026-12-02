# Board Accuracy Gates Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Stop the four misses seen in the 2 Dec baseline run by checking them in code instead of trusting the agent model's judgment.

**Architecture:** The triage script already reads every saved message (with its 255-character bodyPreview) and the completeness gate already refuses a board until each row is a card or has a reason. We add three facts to the triage rows (promise sentences, a cut-off preview flag, the user's own name), three gate rules that use them, and a VIP and topic match inside the brief-ui script. The agent keeps writing board.json, and the gate sends rows back when they are wrong.

**Tech Stack:** Python 3 standard library only, unittest. Live deploy into the Glean agent `9953ac0a90ab49c9b72298bfd3b89815` (draft) by the browser textarea method used all session.

**Spec:** the Findings section below (from the 2 Dec 12:55 brief compared with the seeded cases) and `glean-agents/perimeter-email-agent/specs/v2/stage-9.md` (Steps 3B, 3F, 6C, 6D).

## Findings (the spec)

1. Your own promises in sent mail were missed: "I'll get back to you soon on the budget" (Bob) and "deadline will be provided by tomorrow by EOD" (Alice). Both sat in Left out as "No ask".
2. Bob's mail with three promises became one commitment row. Step 6C says one row per promise.
3. Carol's "Q1 hiring plan" ask sits after a long opening, past the preview. The agent did not read the body and wrote "No ask".
4. Dana and Alice are saved VIPs, but no card carried a VIP tag and the VIP tile showed 0.
5. Earlier run: a commitment named the user as the other person ("You promised Kishan Gajipara").

## Is the model the cause?

Partly. Runs use GPT-5.6 Luna, and every miss above is a judgment the model makes fresh each run, which is why results change run to run (20, 13, 7, 12 cards on the same mailbox). A stronger model would likely miss less, but no model is reliable on all of these every time. The fix that worked for missing cards and for the "Hi Kishan," asks was a code check that refuses a wrong board, and this plan applies the same pattern. A one-off comparison run on another model is optional and listed in Task 6.

## Global Constraints

- Python standard library only. No new dependencies.
- Never write an em dash or a semicolon in any agent-facing text (instructions, skill files, printed gate lines).
- Skill folder names, sub-agent names and the `Daily brief:` subject prefix never change.
- The main instruction must stay under 32,000 characters (340 left today). Prefer skill and data-guide text over main-instruction text.
- Deploy to both `brief-ui` copies (main agent and email-brief) and verify by sha256 after a reload. Never touch the published agent's history.
- Every live change ends with one board run and a check of the received Outlook email.

## Review Focus

1. A promise inside quoted older text (a reply that quotes your earlier "I'll send it") must not count as a new promise. Test in Task 1.
2. A negated or conditional promise ("I can't cover", "I will if the budget clears") must not count. Test in Task 1.
3. A thread whose newest sent message fulfils or withdraws the promise ("Here is the deck", "Sorry, I can't") must not require a commitment. Test in Task 2.
4. A VIP entry that is a first name only ("dana") must match "Dana Whitfield (VP)" but must not match "Danavan". Test in Task 4.
5. A cut-off preview on automated mail must not trigger the full-read rule. Test in Task 3.

---

### Task 1: Promise sentences and cut-off previews in the triage rows

**Files:**
- Modify: `glean-agents/perimeter-email-agent/skills/triage-board/scripts/triage.py` (in `triage()` rows and `render()` lines)
- Test: `glean-agents/perimeter-email-agent/skills/triage-board/tests/test_triage.py`

**Interfaces:**
- Produces: `promise_sentences(text: str) -> list[str]`, the promise sentences in one message preview.
- Produces: in `triage()` result, each inbound row gains `'promises': list[str]` and `'previewCut': bool`. Each awaiting (sent) row gains `'promises': list[str]`. The result gains `'me_name': str`, the display name on the user's sent mail.
- Produces: `render()` adds `promises N` before `cid` on I and W lines, and `cut` or `full` after `age` on I lines.

- [ ] **Step 1: Write the failing tests**

```python
def test_promise_sentences_find_one_per_promise_and_skip_negated_conditional_and_quoted(self):
    t.promise_sentences("I'll send the forecast by Friday. I will approve the terms by Monday.")  # 2 items
    t.promise_sentences("I'm making sure that deadline will be provided by tomorrow by EOD.")  # 1 item
    t.promise_sentences("I'll get back to you soon on the budget.")  # 1 item
    t.promise_sentences("Sorry, I can't cover Thursday after all.")  # []
    t.promise_sentences("I will review it if the budget clears.")  # []
    t.promise_sentences("Thanks.\n> On Monday Kishan wrote:\n> I'll send it Friday.")  # []
    t.promise_sentences("Can you send the quote by Thursday?")  # []

def test_triage_marks_promises_cut_previews_and_my_name(self):
    # build mail with: one sent message to Bob "I'll get back to you soon on the budget." from "Kishan Gajipara"
    # one inbound message whose bodyPreview is 255 chars with no question mark
    # assert awaiting row promises == ["I'll get back to you soon on the budget."]
    # assert inbound row previewCut is True, a 60-char preview gives False
    # assert result['me_name'] == 'Kishan Gajipara'
```

Write both with real assertEqual calls using the values in the comments.

- [ ] **Step 2: Run to see them fail**

Run: `cd glean-agents/perimeter-email-agent/skills/triage-board && python3 -m unittest tests.test_triage -v`
Expected: FAIL, `promise_sentences` not defined.

- [ ] **Step 3: Implement**

`promise_sentences`: drop lines starting with `>` and everything after a line matching `On .* wrote:`, split into sentences on `. ! ?` and line breaks, keep a sentence when it matches `\b(I|we)('ll| will| shall| am going to|'m going to|'m making sure| am making sure)\b` or `\bwill be (provided|sent|shared|delivered|ready)\b`, and drop it when it also matches `\b(can't|cannot|won't|will not|not|if|unless)\b`. `previewCut` is `len(bodyPreview) >= 250`. `me_name` is the `from.emailAddress.name` of the newest sent message, `''` when none.

- [ ] **Step 4: Run to see them pass**

Run: same command. Expected: all pass.

- [ ] **Step 5: Commit**

```bash
git add glean-agents/perimeter-email-agent/skills/triage-board
git commit -m "feat(triage-board): promise sentences, cut-off preview flag and the user's name in the triage rows"
```

### Task 2: Commitment rules in the completeness gate

**Files:**
- Modify: `glean-agents/perimeter-email-agent/skills/triage-board/scripts/board_gate.py` (`missing()`, `excluded()`, `main()`)
- Modify: `glean-agents/perimeter-email-agent/skills/triage-board/SKILL.md` (rules list)
- Modify: `glean-agents/perimeter-email-agent/skills/brief-ui/references/data_schema.md` (row gets `cid`)
- Modify: `glean-agents/perimeter-email-agent/skills/brief-ui/scripts/components.py` (`EXCLUDED_LABELS` gains `'COMMIT': 'In Commitments'`)
- Test: `glean-agents/perimeter-email-agent/skills/triage-board/tests/test_board_gate.py`, `.../brief-ui/tests/test_components.py`

**Interfaces:**
- Consumes: Task 1 `promises`, `me_name`.
- Produces: `commitment_gaps(result, board) -> list[tuple[str, str]]`, (label, subject plus note) for each row that needs commitment work.
- Produces: `excluded()` gives code `COMMIT`, reason `Tracked under Commitments`, for a non-card row whose cid is on a commitment row.

- [ ] **Step 1: Write the failing tests**

```python
def test_a_sent_promise_with_no_commitment_row_is_a_gap(self):
    # W1 promises ["I'll send the forecast by Friday."], board commitments mine []
    # commitment_gaps -> [('W1', 'Revised forecast (1 promise, no commitment row with this cid)')]

def test_a_mail_with_three_promises_needs_three_rows(self):
    # I1 promises 3, board commitments others has 1 row with cid of I1
    # -> [('I1', 'Contract status (3 promises, 1 commitment row, write one row per promise)')]

def test_a_thread_whose_newest_sent_message_has_no_promise_needs_nothing(self):
    # W1 promises [] (fulfilled or withdrawn) -> []

def test_a_commitment_that_names_the_user_is_a_gap(self):
    # me_name 'Kishan Gajipara', a mine row who 'Kishan Gajipara'
    # -> one gap whose note contains 'who is the user, name the other person'

def test_a_row_tracked_under_commitments_is_labelled_so_in_left_out(self):
    # excluded() for a non-card W row whose cid is on a commitment row -> code 'COMMIT', reason 'Tracked under Commitments'
```

Write each with assertEqual on the exact tuples above. Add `co.excluded_views` test in test_components: code `COMMIT` gives label `In Commitments`.

- [ ] **Step 2: Run to see them fail**

Run: `cd glean-agents/perimeter-email-agent/skills/triage-board && python3 -m unittest tests.test_board_gate -v`
Expected: FAIL, `commitment_gaps` not defined.

- [ ] **Step 3: Implement**

`commitment_gaps`: count commitment rows by `cid` (mine for W rows, others for I rows), compare with `len(promises)`, and add the user-name check for every row. In `main()` run it after `missing()` and print its gaps with the same format and exit code 1, with the closing line: `Write one commitment row per promise with the cid of its thread, or if the promise was kept or withdrawn later in the thread say so in classified.json as "KEPT: <words>" for that label, then run the gate again.` Add `KEPT` to `CODES` and let a `KEPT` reason clear a commitment gap. Add the `cid` field to the data guide row line and one rule to SKILL.md describing the new gate lines.

- [ ] **Step 4: Run all triage-board and brief-ui tests**

Run: `python3 -m unittest discover -s tests` in both skill folders.
Expected: all pass.

- [ ] **Step 5: Commit**

```bash
git add glean-agents/perimeter-email-agent/skills
git commit -m "feat(gate): one commitment row per promise, never the user as the other person, In Commitments label"
```

### Task 3: Full-read rule for cut-off previews

**Files:**
- Modify: `glean-agents/perimeter-email-agent/skills/triage-board/scripts/board_gate.py` (`code_problem()`)
- Test: `glean-agents/perimeter-email-agent/skills/triage-board/tests/test_board_gate.py`

**Interfaces:**
- Consumes: Task 1 `previewCut`.
- Produces: `code_problem()` returns the note ` (the preview was cut off, read the full message before calling it INFO, then say "read in full" in the reason)` for an INFO reason on a `previewCut` row whose reason lacks `read in full`.

- [ ] **Step 1: Write the failing tests**

```python
def test_info_on_a_cut_off_preview_needs_a_full_read(self):
    # row previewCut True, auto False, reason 'INFO: no request in this message'
    # -> code_problem returns the note above
    # same row, reason 'INFO: read in full, only an update on the lease' -> ''

def test_a_cut_off_automated_mail_needs_nothing(self):
    # row previewCut True, auto True -> never a gap (automated rows need no reason)
```

- [ ] **Step 2: Run to see them fail.** Expected: FAIL on the first test.

- [ ] **Step 3: Implement** the check inside `code_problem()` before the existing return.

- [ ] **Step 4: Run all triage-board tests.** Expected: all pass.

- [ ] **Step 5: Commit**

```bash
git commit -am "feat(gate): an INFO reason on a cut-off preview needs a full read"
```

### Task 4: VIP and topic tags set by the script

**Files:**
- Modify: `glean-agents/perimeter-email-agent/skills/brief-ui/scripts/components.py` (new `mark_vip_topics`)
- Modify: `glean-agents/perimeter-email-agent/skills/brief-ui/scripts/render.py` (call it once after the board is loaded, both modes)
- Test: `glean-agents/perimeter-email-agent/skills/brief-ui/tests/test_components.py`, `test_chat_mode.py`

**Interfaces:**
- Consumes: `vip_pills(line) -> list[str]` (exists), `first_name(person) -> str` (exists).
- Produces: `mark_vip_topics(data: dict) -> dict`, sets `vip: True` on a card or waiting card whose person or recipients contain a VIP entry as a whole word, and `topic: <phrase>` when a TOPIC phrase is in the subject or ask. Existing true marks stay.

- [ ] **Step 1: Write the failing tests**

```python
def test_vip_entry_matches_a_whole_name_word_only(self):
    data = {'vipLine': 'VIP: dana | TOPIC: pricing sheet',
            'must': [{'person': 'Dana Whitfield (VP)', 'subject': 'Board pack'},
                     {'person': 'Danavan Roy', 'subject': 'Updated pricing sheet'}]}
    out = co.mark_vip_topics(data)
    # out['must'][0]['vip'] is True, out['must'][1].get('vip') is falsy
    # out['must'][1]['topic'] == 'pricing sheet'

def test_chat_tile_counts_script_marked_vips(self):
    # run_chat with vipLine 'VIP: dana' and a must card from 'Dana Whitfield (VP)' with no vip field
    # assert 'data-vip="1"' in html and the VIP and topic items tile shows 1
```

- [ ] **Step 2: Run to see them fail.** Expected: FAIL, `mark_vip_topics` not defined.

- [ ] **Step 3: Implement** with `re.search(rf'\b{re.escape(name)}\b', person, re.I)` per VIP entry, and a case-insensitive substring test per TOPIC phrase.

- [ ] **Step 4: Run all brief-ui tests.** Expected: all pass.

- [ ] **Step 5: Commit**

```bash
git commit -am "feat(brief-ui): VIP and topic tags set from the saved list, not left to the agent"
```

### Task 5: Deploy

**Files:** none new. Rebuild `skills/brief-ui.zip` and `skills/triage-board.zip` with `python3 build_zip.py <name>`.

- [ ] **Step 1:** Push `triage.py` and `board_gate.py` into the main agent's `triage-board` skill, and `components.py` and `render.py` into both `brief-ui` copies, by the textarea method. Edit `SKILL.md` (triage-board) and `data_schema.md` (both brief-ui copies) by the ProseMirror method.
- [ ] **Step 2:** Reload and compare every file's sha256 prefix with the local file. Expected: all match.

### Task 6: Verify against the seeded cases

- [ ] **Step 1:** Run the board (morning, defaults). Expected in the received email:

| Case | Expected |
|---|---|
| Revised forecast (Dana) | Commitments, Mine |
| Budget question (Bob) | Commitments, Mine, no due date |
| Project Deadline Approval (Alice) | Commitments, Mine, or Left out as "In Commitments" |
| Leadership deck, Support rota | Not in Commitments (kept and withdrawn) |
| Contract status (Bob) | Three rows under Others owe me |
| Q1 hiring plan (Carol) | A card asking for the hiring plan by Friday |
| Dana and Alice cards | VIP tag, VIP tile above 0 |

- [ ] **Step 2 (optional):** One comparison run with a different agent model, if Glean allows it, to see how much of the gap is the model.
- [ ] **Step 3:** Commit all remaining changes after the user says so.
