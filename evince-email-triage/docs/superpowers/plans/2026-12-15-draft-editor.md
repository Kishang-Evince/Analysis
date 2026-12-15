# Draft Editor and Copy to Copilot Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make the draft buttons on the board page work. A reader writes or revises a reply body, saves it to the local data file, and copies a prompt that Copilot can run to create the Outlook draft.

**Architecture:** The page stays one self-contained HTML file. A native dialog holds the editor. The page calls the existing `/draft` and `/draft/delete` routes of the board server. Copy to Copilot builds the prompt text in the page and copies it to the clipboard. Nothing is sent, and no mailbox write happens.

**Tech Stack:** Python standard library (`phases_ui.py`, `board_server.py`, `local_data.py`), vanilla JavaScript in the page, `unittest`.

**Spec:** None. The design is the conversation of 2026-12-15. The rulings in this plan stand in for a spec.

## Global Constraints

- Reply body only. The prompt and the editor carry no thread context.
- Drafts are reply drafts. Nothing sends, nothing deletes mail, and no category is set.
- Stored keys are `messageId`, `subject`, `bodyHtml`, `revised`. Those are the keys `local_data.py` writes.
- The data file is `~/.claude/evince-email-triage/data.json`, or the path in `BOARD_DATA`.
- Every card value is escaped when drawn. Embedded JSON escapes `<` as `<`.

## Review Focus

1. A card with no `cid` cannot get a draft, and the page must say so instead of saving under an empty id.
2. A body with `</script>` or quotes must not break the page or the prompt.
3. A draft saved from one page must not change any other draft or any board card.
4. Copy must still work when the clipboard API is missing or refused.
5. Saving with an empty body must be refused in the page before the request, and the server refuses it too.

---

### Task 1: Editor dialog markup and draft data in the page

**Files:**
- Modify: `claude-skills/brief-ui/scripts/phases_ui.py` (function `drafts_html`, the `build` return, `ICSS`)
- Test: `claude-skills/brief-ui/tests/test_draft_ui.py` (create)

**Interfaces:**
- Consumes: `drafts_html()` already in `phases_ui.py`, reading `d['drafts']` as a list of dicts with `messageId`, `subject`, `bodyHtml`.
- Produces: in interactive mode only, a `<dialog id="draft-dlg">` with `<select id="draft-card">`, `<input id="draft-subject" readonly>`, `<textarea id="draft-body">`, and buttons `id="draft-save"`, `id="draft-delete"`, `id="draft-cancel"`, `id="draft-copy-prompt"`. Also `<script type="application/json" id="drafts-data">` holding the drafts and the cards that have a `cid`.

- [ ] **Step 1: Write the failing tests**

```python
import json
import unittest
from test_phases_design import board
import phases_ui

class DraftUi(unittest.TestCase):
    def test_interactive_page_has_the_editor_dialog(self):
        page = phases_ui.render(board(), interactive=True, token='t', rev='r')
        for part in ('id="draft-dlg"', 'id="draft-card"', 'id="draft-subject"', 'id="draft-body"',
                     'id="draft-save"', 'id="draft-delete"', 'id="draft-cancel"', 'id="draft-copy-prompt"',
                     'id="drafts-data"'):
            self.assertIn(part, page)

    def test_default_page_has_no_editor(self):
        self.assertNotIn('draft-dlg', phases_ui.render(board()))

    def test_embedded_draft_data_cannot_close_the_script(self):
        b = board()
        b['drafts'] = [{'messageId': 'm1', 'subject': 'x</script>', 'bodyHtml': '</script><b>'}]
        page = phases_ui.render(b, interactive=True, token='t', rev='r')
        self.assertNotIn('x</script>', page)
        self.assertNotIn('</script><b>', page)

    def test_only_cards_with_an_id_go_in_the_card_list(self):
        b = board()
        b['must'][0].pop('cid')
        page = phases_ui.render(b, interactive=True, token='t', rev='r')
        data = json.loads(page.split('id="drafts-data">', 1)[1].split('</script>', 1)[0])
        self.assertNotIn('Audit evidence', [c['subject'] for c in data['cards']])

- [ ] **Step 2: Run the tests to verify they fail**

Run: `python3 -m unittest discover -s claude-skills/brief-ui/tests -p 'test_draft_ui.py'`
Expected: FAIL, the editor ids are not in the page.

- [ ] **Step 3: Add the dialog, the data block and the styles**

In `phases_ui.py`, add the dialog and the `drafts-data` block inside `drafts_html()` when `interactive` is true. The list of cards comes from the same numbering as the board (order: must, waitingYou, waiting, review), and only cards with a non-empty `cid` are listed. Write the JSON with `js_literal`-style escaping (`<` becomes `<`). Add dialog styles to `ICSS` using the existing tokens (`--ink`, `--line`, `--accent`).

- [ ] **Step 4: Run the tests to verify they pass**

Run: `python3 -m unittest discover -s claude-skills/brief-ui/tests -p 'test_draft_ui.py'`
Expected: OK

- [ ] **Step 5: Commit**

```bash
git add claude-skills/brief-ui/scripts/phases_ui.py claude-skills/brief-ui/tests/test_draft_ui.py
git commit -m "feat(brief-ui): draft editor dialog markup and draft data in the page" -- claude-skills/brief-ui/scripts/phases_ui.py claude-skills/brief-ui/tests/test_draft_ui.py
```

### Task 2: Editor behaviour: create, revise, save, delete

**Files:**
- Modify: `claude-skills/brief-ui/scripts/phases_ui.py` (a new `DJS` script string, appended to the interactive script)
- Test: `claude-skills/brief-ui/tests/test_draft_ui.py`

**Interfaces:**
- Consumes: the ids from Task 1; `POST /draft` (body `{messageId, subject, bodyHtml}`) and `POST /draft/delete` (body `{messageId}`), both with `X-Board-Token`.
- Produces: `DJS` in the page. Behaviour: `#draft-create` opens the dialog empty with the first listed card selected; `.draft-revise[data-id]` opens it filled from `drafts-data`; `#draft-card` change fills the subject; `#draft-save` refuses an empty body in the page, sends `POST /draft`, reloads on 200 and shows the server error otherwise; `#draft-delete` sends `POST /draft/delete` for the open draft and reloads.

- [ ] **Step 1: Write the failing tests**

Test that the page's `DJS` string contains the calls, the token header, and the three route paths:

```python
def test_script_posts_to_the_draft_routes_with_the_token(self):
    page = phases_ui.render(board(), interactive=True, token='t', rev='r')
    for part in ("'/draft'", "'/draft/delete'", 'X-Board-Token', 'draft-create', 'draft-revise'):
        self.assertIn(part, page)

def test_empty_body_is_refused_in_the_page(self):
    page = phases_ui.render(board(), interactive=True, token='t', rev='r')
    self.assertIn('Write the reply first', page)
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `python3 -m unittest discover -s claude-skills/brief-ui/tests -p 'test_draft_ui.py'`
Expected: FAIL, the route strings are missing.

- [ ] **Step 3: Add the `DJS` behaviour**

Write `DJS` as a self-contained IIFE. It reads `drafts-data` with `JSON.parse`. It never builds HTML from draft text: it sets `.value` and `.textContent`. Errors from the server show in a `role="status"` line inside the dialog.

- [ ] **Step 4: Run the tests to verify they pass**

Run: `python3 -m unittest discover -s claude-skills/brief-ui/tests -p 'test_draft_ui.py'`
Expected: OK

- [ ] **Step 5: Commit**

```bash
git add claude-skills/brief-ui/scripts/phases_ui.py claude-skills/brief-ui/tests/test_draft_ui.py
git commit -m "feat(brief-ui): draft editor create, revise, save and delete in the page" -- claude-skills/brief-ui/scripts/phases_ui.py claude-skills/brief-ui/tests/test_draft_ui.py
```

### Task 3: Copy to Copilot prompt

**Files:**
- Modify: `claude-skills/brief-ui/scripts/phases_ui.py` (`DJS`, a `copyPrompt` function, and the `.draft-copy` handler)
- Test: `claude-skills/brief-ui/tests/test_draft_ui.py`

**Interfaces:**
- Consumes: `drafts-data`, the `messageId` and `subject` of the draft, and `bodyHtml`.
- Produces: a prompt of this exact shape, built in the page:

```text
Create an Outlook reply draft. Do not send it.
Reply to message ID: <messageId>
Subject: <subject>
Body (plain text):
<body>
```

Copy uses `navigator.clipboard.writeText`. If that is missing or refused, it selects a hidden textarea and calls `document.execCommand('copy')`. The status line shows "Copied. Paste it into the chat." or "Could not copy. Select the text in the editor and copy it."

- [ ] **Step 1: Write the failing tests**

```python
def test_copy_prompt_says_do_not_send_and_names_the_message(self):
    page = phases_ui.render(board(), interactive=True, token='t', rev='r')
    self.assertIn('Do not send it.', page)
    self.assertIn('Reply to message ID:', page)

def test_copy_has_a_fallback_when_the_clipboard_is_refused(self):
    page = phases_ui.render(board(), interactive=True, token='t', rev='r')
    self.assertIn("execCommand('copy')", page)
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `python3 -m unittest discover -s claude-skills/brief-ui/tests -p 'test_draft_ui.py'`
Expected: FAIL, the strings are missing.

- [ ] **Step 3: Implement `copyPrompt` in `DJS`**

Build the prompt string in JavaScript from the draft object. Use the fallback when `navigator.clipboard` is missing or its promise rejects. Remove the hidden textarea after the copy.

- [ ] **Step 4: Run the tests to verify they pass**

Run: `python3 -m unittest discover -s claude-skills/brief-ui/tests -p 'test_draft_ui.py'`
Expected: OK

- [ ] **Step 5: Commit**

```bash
git add claude-skills/brief-ui/scripts/phases_ui.py claude-skills/brief-ui/tests/test_draft_ui.py
git commit -m "feat(brief-ui): copy a draft prompt for Copilot from the page" -- claude-skills/brief-ui/scripts/phases_ui.py claude-skills/brief-ui/tests/test_draft_ui.py
```

### Task 4: Update docs/plan.md Milestones 0.1 and 4.2

**Files:**
- Modify: `docs/plan.md` (Milestone 0.1 Task 0.1, Milestone 4.2 Task 4.2)

**Interfaces:**
- Consumes: `local_data.py` as built (path, keys).
- Produces: the two sections state the built path `~/.claude/evince-email-triage/data.json` (override `BOARD_DATA`), the built module `claude-skills/brief-ui/scripts/local_data.py`, and the built keys:
  - `ignored`: list of `{cid, subject, ignoredAt}`
  - `drafts`: list of `{messageId, subject, bodyHtml, revised}`
  - Not built yet, listed as deferred: `undoStack`, `vipList`, `topicList`, `writingStyle`.

- [ ] **Step 1: Check the lines to change**

Run: `grep -n "data_store\|cardId\|revisedBody\|undoStack" docs/plan.md`
Expected: the lines under Task 0.1 (step 1 and step 3) and Task 4.2 (steps 2 and the file list).

- [ ] **Step 2: Replace the schema and module lines**

Edit Task 0.1 step 1 to the built schema, and step 3 to `claude-skills/brief-ui/scripts/local_data.py`. Edit Task 4.2 step 2 to the built `drafts` keys. Edit Task 4.2 files list to name `local_data.py`. Mark the deferred keys as `(deferred)`.

- [ ] **Step 3: Check the file**

Run: `grep -n "local_data\|messageId\|deferred" docs/plan.md`
Expected: the new lines appear, and no `cardId` or `revisedBody` remains in Milestones 0.1 and 4.2.

- [ ] **Step 4: Commit**

```bash
git add docs/plan.md
git commit -m "docs: plan milestones 0.1 and 4.2 match the built data file and draft keys" -- docs/plan.md
```

---

## Self-Review

- Spec coverage: none, the design is the conversation. Reply-body-only, copy prompt, no send, and the data file path are all covered by Tasks 1 to 3 and Global Constraints.
- Step scan: the Task 1 tests are complete code and each names its assertion.
- Type consistency: keys `messageId`, `subject`, `bodyHtml`, `revised` used the same in Tasks 1 to 4 and `local_data.py`.
- Review Focus: items 1 to 5 each map to a test or a page check in Tasks 1 to 3.
