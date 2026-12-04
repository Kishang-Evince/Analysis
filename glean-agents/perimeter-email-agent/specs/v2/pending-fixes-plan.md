# Outlook Action Board V2: plan for the pending points

Written 4 Dec 2026. Rule for this plan: every fix is made and tested locally first. The Glean agent is updated once, with all fixes together, after this plan is approved. One board run then verifies the whole batch.

Status words: Ready (fixed locally, tests pass), To do, Decision (needs the user or the client), Accept (recorded as a known gap).

## 1. Where things stand

- The Glean draft matches the local files up to the four fixes of batch 0 below.
- The board run of 4 Dec (3:07 PM brief, board check ok 121 of 121 rows, 11 calendar events) checked batch 0 and the calendar test events. Results are in the tables below.
- Local tests: triage skill 179 pass, brief layout 166 pass, test mailer 223 pass.
- Batch 1 was uploaded to the Glean draft on 4 Dec (board check, triage script, one skill example), verified by hash, and a verification run was started. That run (3:44 PM brief, board check ok 121 of 121) showed two faults, items 1.9 and 1.10. Both were fixed locally, uploaded together and verified by hash, and a second verification run was started. The second run (4:01 PM brief, board check ok 121 of 121) passed 1.10 and showed item 1.11. Item 1.11 was fixed, uploaded and verified by hash, and a third verification run was started.

## 2. Batch 0: already in the Glean draft, waiting for the run result

| # | Point | Change | Check in the brief |
|---|---|---|---|
| 0.1 | Weak meeting prep links | Links to cancellation notices and Low confidence links are dropped with their status lines | Passed. The standup now reads "nothing to prep" |
| 0.2 | Prep line filter too wide (A4) | Only lines where the sub-agent describes its own lookup are dropped | No real line was lost. Unit tested |
| 0.3 | No overlap note on unsummarized meetings (M2) | The entry keeps its "overlaps" alert | Not seen, no unsummarized meeting overlapped. Unit tested |
| 0.4 | Count line says "noise" | The brief layout rewrites it to "with no ask or left for later" | Passed: "32 with no ask or left for later" |

## 3. Batch 1: to fix locally, then one upload

Items 1.1 to 1.3 come from the calendar test events. Their result is filled in from the run before any code is written.

| # | Point | Status | Planned change | Where | Test first |
|---|---|---|---|---|---|
| 1.1 | Related cards by attendee (M5) | Passed in the run, no change. Orion check-in lists three Alice Morgan cards, Pluto check-in (Alice Chen) lists none | None if Orion check-in lists Alice Morgan's cards and Pluto check-in does not. Otherwise fix the address and full name match | Board check | A card links to the meeting with its sender's address, not to the one with only a shared first name |
| 1.2 | More than 8 meetings (M1) | Passed in the run, no change. Eight meetings have prep, Access audit and Facilities walkthrough read "Not summarized" | None if 8 meetings have prep and the rest read "Not summarized" | Main instruction and board check | An entry past the cap keeps title, time and alerts only |
| 1.3 | New in the run: a meeting links its own invite as prep ("High: Orion check-in, Invite sent to Alice Morgan") with an invented open point | Ready | A link whose title is an invitation, or whose status says an invite was sent, is dropped with its status lines | Board check | Done |
| 1.4 | A recipient is named from the address ("Kishan Evdpl") when the thread gives no display name | Ready | Keep the name the mail system shows for that address anywhere in the mailbox window, not only in this thread | Triage script | A recipient with a display name in another thread gets that name |
| 1.5 | Must do today count differs between runs (8 to 13 on the same mail) | Explained, no change | The board check already forces every card with a due date of today or earlier into Must do today. The count moves with the day (42 on Friday 4 Dec, when the Friday asks came due) and with how the agent resolves a vague due such as "urgent". The second part is model wording, see accepted gap 3.2 | None | The existing due today test |
| 1.6 | End-of-day: an attendance ask for a meeting that already passed is sometimes left out | Ready | State the rule once: it stays until the day after the meeting | Triage skill text | A worked example |
| 1.7 | Test mailer: 22 old failing tests | Done | All 22 tested the brief-render skill retired in commit b8c26cb. Removed with the user's approval: three test files, two helpers only they used, two tests of the old contract and one snapshot test. The suite now passes 223 of 223 | Test mailer | The suite itself |
| 1.9 | Found in the verification run: Orion check-in still shows "Invite sent to Alice Morgan" with an invented open point, because the sub-agent wrote it without a title line | Ready | Loose prep lines that say an invite was sent are dropped with the status lines after them. "No related email found" stays | Board check | Done |
| 1.10 | Found in the verification run: the Q1 promise is listed twice under the newest sender, not once under the person who made it | Ready | The triage table names who made each promise when it is not the sender ("promises 1 by Kishan Patel"). The board check refuses an Others owe me row that names someone else | Triage script, board check, triage skill text | Done |
| 1.11 | Found in the second run: Orion check-in links its own invite under the meeting title ("High: Orion check-in, Scheduled with Teams details included"), and a working note about a continuation token shows under Quarter planning day | Ready | A link with the meeting's own title whose status only says scheduled or Teams details is dropped. Notes that say the sub-agent is retrieving a page or mention a continuation token are dropped | Board check | Done |
| 1.12 | Seen in the second run: two Alice rows read "Look at the delivery confirmation request" | Explained, no change | They come from two different threads (E19-01 and E21-01), so two rows are correct | None | None |
| 1.8 | Test mailer: replies to Outlook requests need Message-IDs copied by hand (R2) | Ready, command "npm run ids" | A small command that takes the subjects and IDs in one paste and writes the request list | Test mailer | The command writes the list from a sample paste |

## 4. Batch 2: checks that cost a run

| # | Point | Status | Plan |
|---|---|---|---|
| 2.1 | Run cost and time (R1) | Approved by the user | One run in the default reasoning mode on the same mailbox. Compare cards, the board check line, time and credits with the 1:14 PM run of 4 Dec. The mode is set back afterwards |
| 2.2 | Verification of batch 1 | To do | One run after the single upload. Not combined with 2.1 unless the user says so, a failure must point at one cause |

## 5. Accepted gaps

| # | Point | Why |
|---|---|---|
| 3.1 | Sent Items past 100 messages (U4) | Needs about 100 mails sent by hand. The paging check for the sent query is unit tested |
| 3.2 | Wording differs from run to run (A5) | Model output. The board check stops wrong answers, not different words |
| 3.3 | Topics tagged by meaning (A6) | The client chose meaning over strict matching |
| 3.4 | Calendar test events are made by hand (R3) | Test only |

## 6. Decisions that are not code

| # | Point | Who | Note |
|---|---|---|---|
| 4.1 | Card density, about 40 cards in Waiting on your response (C1) | Client | No draft requested by the user |
| 4.2 | Labels readers do not understand (C3) | Client | No draft requested by the user |
| 4.3 | Chat link inside the email (C4) | Glean | Feature request, no draft requested by the user |
| 4.4 | Personal schedules (R5) | Each user | Check the schedule after Publish |

## 7. Order of work

1. Read the run result. Fill in 1.1 to 1.3 and the checks of batch 0.
2. Fix batch 1 locally, a failing test first for each item. Run both test suites and the mailer suite.
3. Show the user the list of changed files and the test results. Wait for approval.
4. One upload to the Glean draft: the triage scripts, the triage skill text, the brief layout files in both copies. Verify each by hash after a reload.
5. One verification run (2.2). Record the result in release-gaps.md.
6. The comparison run (2.1).
7. Commit when the user says commit.
8. Release: push the branch, publish the Glean draft, each on the user's word. Then remove the test data: the calendar events of 3 and 4 Dec, the five reply drafts, the leftover bulk paging mail.

## 8. What is not in this plan

- No change to the main instruction text unless an item above needs it. It has 340 characters left.
- No new features.

## 9. Notes from the run of 4 Dec

- Must do today held 42 cards. Today is Friday 4 Dec, and most test asks are due Friday, so they are due today. This is correct, not a fault, and it explains part of the count differences in 1.5.
- A brief sent at 1:59 PM is in Sent Items that this work did not start. Its origin is not known (a second run or a schedule).
- The calendar had 11 events. Offsite day and All-hands of 7 Dec no longer show.
