# Handoff

> Generated: 2026-12-03, about 19:00 IST
> Project: /home/kishan-gajipara/Kishan/Files/Stratos AI/Analysis (branch feat/outlook-board-v2)
> Session summary: testing the untested cases U1 to U7 of the Glean agent "Outlook Action Board V2" one by one, fixing each fault found, deploying to Glean and verifying with a real board run.

## Goal

Get the Glean agent "Outlook Action Board V2" release ready. It reads the user's Outlook mailbox and calendar and builds a board (Must do today, Waiting on your response, Waiting on others, Review quickly, Commitments, Meeting prep) shown in chat and mailed as a brief. The current work is section 3 of `glean-agents/perimeter-email-agent/specs/v2/release-gaps.md`, "Cases not tested in this round", U1 to U7, tested one by one. U1 to U6 are done and committed. U7 (real mailboxes with display names and long threads) is in progress: both U7 bug fixes are deployed and a verification rerun was started at about 18:57. After U7: commit when the user says "commit", then push and Publish in Glean only when the user asks.

## Current State

**Working (verified in Preview runs and in the received brief):**
- U1 end-of-day: only past-due Must do cards and sent asks waiting 4+ days, no Commitments or Meeting prep (render enforces it).
- U2 SHOW_ settings: board.json `hide` list drops sections, chat-only sends no email, CREATE_DRAFTS yes makes 5 reply drafts.
- U3 Ignore N, Ignore selected, Undo N.
- U4 read inbox paging past 100 (sent past 100 not tested).
- U5 out-of-office and bounce keep a request waiting, reply-all, Cc-only reply.
- U6 asks and due dates in Italian, Portuguese, Dutch, Hindi, Japanese.
- U7 first run (6:47 PM brief): real display names show ("Kishan Evince 002", "Kishan Patel", "Dharmesh Patt", "Nirali Vaishnani"), commitment "Kishan Patel promised you, Send Q1 vendor costs, Due Dec 7".

**U7 bugs found in the 6:47 PM brief, both fixed and deployed, rerun NOT yet checked:**
- Bug 1: group card "Q1 vendor review [U7]" said "Replied: Kishan Patel, Nirali Vaishnani" although they only wrote "Yes, I will." and "Yes". Cause: `ANSWER_WORD` in triage.py included yes/no. Fixed by the other session ("Finish U7 real-mailbox test"): `is_ack(text, request=None)`, a short yes or "yes I will" without digits or attachment is an acknowledgement when the request asks to send/share/provide/deliver/etc. Deployed triage.py hash `97887df138bebe16`.
- Bug 2: one conversation got two Waiting on others cards (61 "Re: Q1 vendor review [U7]" for my follow-up to Kishan Patel, 62 the group request). Fixed here: `duplicate_cards(board)` in board_gate.py, the gate refuses a board with more than one card per cid ("refused N conversations with more than one card"). Deployed board_gate.py hash `b494cec85fb2b71b`.

**Open, not fixed (recorded in release-gaps.md):** Cc-only card does not name Alice as still waiting (E17-03), Weekly ops standup prep links an unrelated mail as a low confidence recency match, chat-board commitment rows wrap one word per line, the 22 pre-existing failing mailer tests (`npm test` in test-mailer: 227 pass, 22 fail, same on HEAD), one leftover "Bulk ask for paging (1 of 80)" mail in the inbox shows as a card, the count line calls held-back asks "noise".

## Files in Play

| File | Why It Matters |
|------|---------------|
| `glean-agents/perimeter-email-agent/skills/triage-board/scripts/triage.py` | Builds the triage table: asks, dates (DATE_WORDS), acks (is_ack), auto replies (AUTO_SUBJECT, `auto` flag on repliesAfter) |
| `glean-agents/perimeter-email-agent/skills/triage-board/scripts/board_gate.py` | The gate that refuses bad boards. New this session: prep_line/WORKING/CITE filters, ROW_LABEL strip, automated_cards exempts sent threads, duplicate_cards |
| `glean-agents/perimeter-email-agent/skills/triage-board/tests/` | unittest suites, run `python3 -m unittest discover -s tests` from `skills/triage-board` (155 pass). Single tests need discover with `-k` because test_board_gate imports test_triage |
| `glean-agents/perimeter-email-agent/skills/brief-ui/scripts/render.py` | Draws chat and email boards. End-of-day filtering, `hide` list, "Waiting: none" cards moved to left-out, `left_out()` helper |
| `glean-agents/perimeter-email-agent/skills/brief-ui/scripts/components.py` | EOD_TITLES, excluded_views (LATER shows "Not overdue" in end-of-day) |
| `glean-agents/perimeter-email-agent/skills/brief-ui/references/data_schema.md` | Board schema the agent follows, has the new `hide` line |
| `glean-agents/perimeter-email-agent/skills/build_zip.py` | `python3 build_zip.py triage-board` or `brief-ui` rebuilds the skill zips after any script edit |
| `glean-agents/perimeter-email-agent/specs/v2/release-gaps.md` | Release checklist. U1 to U6 rows filled in. The U7 row still reads "Only test personas were used..." and must be written after the rerun |
| `glean-agents/perimeter-email-agent/specs/v2/meeting-prep-subagent.md` | Local copy of the meeting-prep sub-agent text (edit in Glean, then update this copy) |
| `glean-agents/perimeter-email-agent/specs/v2/stage-9.md` | Mirror of the main agent instruction text |
| `glean-agents/perimeter-email-agent/test-mailer/send-test-emails.mjs` | Test mailer. Groups X04 (languages), E13-07 (80 paging mails), E17/E19/E20 reply scenarios. `--other` now keeps the sender out of reply-all To |
| `glean-agents/perimeter-email-agent/test-mailer/request-ids.json` | gitignored. Maps a request subject to its Outlook internetMessageId so mailer replies thread (used with `--no-parents`) |
| `/tmp/claude-1000/-home-kishan-gajipara-Kishan-Files-Stratos-AI-Analysis/4dbeea72-1d0e-4e98-8964-e23550b661c9/scratchpad/` | Served by a local http server on 127.0.0.1:8765. Deploy payloads p18 to p28.json live here |

## What Has Been Tried (and Why It Failed)

### Reading the chat board from the Glean canvas
- **What:** scrolling the canvas frame with the wheel, dragging its scrollbar, clicking KPI tiles.
- **Why it failed:** the canvas is a sandboxed frame (contentDocument is null), wheel events do not reach it and scrollbar drags jump unpredictably. Use DELIVERY "chat and email" and read the brief in Outlook web Sent Items with javascript innerText instead.

### Tagging 80 bulk mails via Outlook search "select all"
- **Why it failed:** select-all only covered loaded results, about 4 stayed untagged and became cards. The bulk mails were later moved to Deleted Items (75 conversations), one "(1 of 80)" still remains in the inbox.

### First U5 fix alone
- **What:** marked automatic replies (`auto`) and treated them as no reply.
- **Why it failed:** the older `automated_cards` rule then refused the Waiting card because its thread held an automated mail. Fixed by exempting cids that belong to a sent (awaiting) row.

### A3 "answer word" rule
- **Why it failed later:** "yes" and "no" as answer words made "Yes, I will." count as an answer (U7 Bug 1). Replaced by the request-aware is_ack.

### Outlook deeplink Cc
- **Why it failed:** `cc=` in the compose deeplink is dropped. Type the Cc address, wait about 3 s, click the suggestion.

### Clicking "Preview" when the pane is already open
- **Why it failed:** it toggles the pane closed. Check for `input[type=radio][name="inputs.MODE"]` before clicking Preview. The Preview header "Reset preview" (circular arrow) replays the last inputs and starts a run at once.

## Current Best Theory

Both U7 fixes are correct and deployed. The rerun started about 18:57 (morning, chat and email, no drafts) should show: group card "Q1 vendor review [U7]" with all four still waiting (acknowledgements do not count as replies), exactly one card for that conversation (the group request and my follow-up share one cid), Kishan Patel's promise in Commitments, gate ok. If the gate refuses with "conversations with more than one card", the agent should merge on its retry (SKILL rule 22 allows three tries).

## Update 19:10: rerun checked, U7 row written, three regressions open

The 7:06 PM brief (gate ok 117/117) shows Bug 1 and Bug 2 fixed, and E20-03 now reads "Delivery failed". New regressions, recorded in the U7 row of release-gaps.md:
1. The group ask "Send Q1 vendor costs by Monday" and its other recipients (Kishan Evince 002, Dharmesh Patt, Nirali Vaishnani) vanished. Only card 59 "Re: Q1 vendor review [U7]" remains, asking Kishan Patel about the support contract. Root cause: in triage.py the awaiting row per conversation uses `newest = max(msgs, key=when)` only, so a later follow-up to one person hides the earlier group request. Likely fix: per conversation, union the To recipients and asks of all sent messages, and judge replies per recipient against the sent message that asked them.
2. Kishan Patel's "Yes, I will" promise left Commitments (it was there in the 6:47 PM brief). Probably a side effect of Bug 1: the reply is now an acknowledgement, the model drops it as a promise. Add a SKILL example or keep promise detection independent of is_ack.
3. The card names him "Kanji Yadav" (derived from kanji.yadav363398@gmail.com) instead of the display name "Kishan Patel". Check where the waiting card name comes from (join_people in components.py, or the model) and prefer the display name from the reply's `from`.
UPDATE 19:25: all three fixed and deployed (triage.py 80791ca1c878b413, board_gate.py b494cec85fb2b71b, SKILL.md paragraph after the W1 table line), 158 triage-board tests pass, verification run started about 19:25. Fix 1: sent row uses every asking sent message (union of To, first ask's time and subject, ack judged against the request sent before each reply). Fix 2: inbound row promises include earlier human replies (`older_promises`, kept through apply_bodies via `olderPromises`). Fix 3: `display_names` per thread, table shows "Name <address>" through `named()`. Check the run: one card for "Q1 vendor review [U7]" waiting on all four by display name (Kishan Patel, not Kanji Yadav), Kishan Patel's promise back in Commitments, gate ok. Then update the U7 row in release-gaps.md (the "Open regressions" part).
RESULT 19:35 (7:24 PM brief, gate ok 117/117): Fix 1 and Fix 3 verified (one card, all four waiting by display name, no "Kanji Yadav"). Fix 2 NOT verified: Kishan Patel's promise still absent from Commitments and the gate passed. Next: find out why. Either the agent gave the I line a KEPT/NOPROMISE reason (gate accepts any KEPT), or the live preview of his reply differs from the test. To see the run files, ask in the same Preview chat right after a run is not possible (follow-up chat is a fresh sandbox), so add a temporary debug line to board_gate.py output (print each I line with promises and its classified reason) or make KEPT on an inbound line require a later message in the thread from the same sender. release-gaps.md U7 row is updated with this.
UPDATE 19:50: committed e4d1469 (U7 round). Promise fix deployed, NOT committed, verification run started about 19:50: triage.py `open_promises` (promises whose writer never wrote again), board_gate.py refuses KEPT on an I line with openPromises (KEPT_NOTE) and appends `promise_summary` ("promises I5 KEPT, I9 row") to the "ok" line, SKILL.md example for the U7 thread. Hashes triage ff27593759e237a2, gate 8f3170b70b0d92fc. 161 tests pass. Check: "Gate:" line in the chat reply now lists the promise lines, Commitments has "Kishan Patel ... Send the Q1 vendor costs ... Mon Dec 7". Then update the U7 row and wait for "commit".
UPDATE Dec 4 morning: the 7:38 PM Dec 3 brief showed the promise fix works (Commitments "Kishan Patel promised you, Send the Q1 vendor costs", due shown as No due date) but the group card again said "Replied: Kishan Patel, Nirali Vaishnani". Added `ack_reply_gaps` to board_gate.py: refuses a Waiting card whose Responses line lists as Replied someone whose only replies are acknowledgements or automatic (162 tests pass). Deployed gate hash 5f8ccf4193f88e09 (triage unchanged ff27593759e237a2), verification run started. The old scratchpad was wiped: payloads now go to /tmp/claude-1000/-home-kishan-gajipara-Kishan-Files-Stratos-AI-Analysis/20ef9bb4-4238-427d-8fc1-f38fed0727f3/scratchpad, served by `.claude/launch.json` config "carry-server" (start it with preview_start name carry-server, port 8765). Browser tabs: seed = Outlook, tab-3 = Glean builder. Uncommitted: promise fix, ack_reply_gaps, SKILL example, tests, zip.
UPDATE Dec 4 11:30: committed 3f7a67c. Then fixed (uncommitted, deployed triage fb87344964759272, gate 1f048dca7cd27334, 166 tests): promise_due_gaps (undated promise answering a dated request needs a date), answersRequest + ANSWER_PROMISE_NOTE (NOPROMISE refused on an open promise that answers your request), same_person + waiting_name_gaps (every To recipient without a real reply named under Waiting). Final run 11:22 AM passed all, release-gaps.md U7 row updated. Next: wait for "commit". Remaining open items are cosmetic (due "Monday" not an absolute date, header vs Waiting name spelling), then push and Glean Publish only when the user asks.
Do steps 1 to 5 below only for verification history. Start with these three regressions, tests first, ask the user before another board run.

## Next Steps

1. Check the rerun: in the browser pane tab-25 (Glean edit page `https://app.glean.com/chat/agents/9953ac0a90ab49c9b72298bfd3b89815/edit?v=draft`) read `document.body.innerText.slice(-700)` for the "Gate:" line. Then in tab-28 open Outlook Sent Items, open the newest "Daily brief: morning, Dec 3, 2026" (after 6:57 PM) and extract text around "Q1 vendor review" and "Kishan Patel".
2. Pass criteria: one Waiting on others card for "Q1 vendor review [U7]", its Responses line does not list Kishan Patel or Nirali Vaishnani as replied, it names all four by display name as waiting, Commitments still has Kishan Patel's promise, gate ok.
3. If it fails, fix with tests first in `skills/triage-board` or `skills/brief-ui`, rebuild the zip, deploy (see Key Constraints), verify the hash after a reload, rerun.
4. Write the U7 row in `specs/v2/release-gaps.md` (row starting `| U7 | Real mailboxes |`): what passed, Bug 1 and Bug 2 and their fixes, rerun result. Run `grep -c "—\|;" release-gaps.md` and keep it at 0.
5. Report to the user and wait. Commit only when the user says "commit": `git commit -- <paths>` with only agent files (skills/triage-board*, skills/brief-ui*, specs/v2/release-gaps.md, test-mailer/*.mjs), never the user's staged `Client Comunication/24 Nov, 2026.txt` or the untracked `deliverables/`. End the message with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

## Key Constraints

- Never commit unless the user says "commit". No push, no Glean Publish, no Glean version snapshots unless asked.
- Never write an em dash or a semicolon in agent text, docs or SKILL files.
- Describe work to the user by feature, never by file name. The user gets terse "caveman" style replies.
- Outlook sends only to yopmail test addresses (alice.morgan.test, bob.singh.test, carol.reyes.test, dana.whitfield.test, nobody.test, vendor.sales.test @yopmail.com). The four real mailboxes (kishan.evdpl@gmail.com, kanji.yadav363398@gmail.com, dharmesh.patt@perimeterhealthcare.com, nirali@evincedev.com) were only for U7, confirm each send first. The user said no more real replies: use what is there, otherwise yopmail. Never send to @evincedev.in persona addresses.
- Never type into the Glean Builder Assistant box ("Ask a follow-up"), it edits the agent. The Preview chat box is "Create, ask, or search anything".
- Deploy method: write `{"gate": ..., "triage": ..., "render": ...}` JSON into the scratchpad folder above, in tab-25 navigate to `http://127.0.0.1:8765/`, run `window.name = await fetch('/pNN.json').then(r=>r.text())`, navigate back to the Glean edit page, open the skill dialog ("Edit skill" index 2 = triage-board, 3 = brief-ui), click the file button, set the textarea with the native value setter plus an input event, switch files and back to confirm, click Save. brief-ui has a second copy inside the email-brief sub-agent (open its row, then Edit skill), always deploy both. Verify by reloading and hashing the textareas (sha256, first 16 hex).
- A board run takes about 13 to 18 minutes and 10 credits, avoid needless runs. The Preview plan box can stay stale, the Sent Items brief is the reliable check.
- The user deletes calendar events. Test events still on the calendar: Weekly ops standup (weekly series), Quarter planning day, Vendor call New York.
- The linked session "Finish U7 real-mailbox test" shares this working tree, is idle, and agreed not to touch release-gaps.md.
- Commits this session: ecc569b, cc3bff1, f2e4de0, 6a38e7b. Uncommitted now: U7 Bug 1 (triage.py, test_triage.py), Bug 2 (board_gate.py, test_board_gate.py), triage-board.zip.

## Memory Pointers

- Memory files (index MEMORY.md is auto loaded): glean-meeting-test-events.md (calendar test events), glean-subagent-skill-copies.md (deploy both brief-ui copies), glean-brief-render-skill-facts.md (window.name upload trick), outlook-send-recipients.md (allowed recipients).
- Searches worth re-running: `U7 real mailbox`, `duplicate_cards`, `is_ack request`.
