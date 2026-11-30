# Manual test checklist: 24-Nov-2026 redesign

Run this by hand in Glean on the draft agent "Outlook Action Board V2" (id 9953ac0a90ab49c9b72298bfd3b89815). The published agent is not touched. Plan: `redesign-24nov-plan.md`. Spec: `redesign-24nov-spec.md`.

Mark each line Pass or Fail and write what you saw next to a Fail.

## 0. Before you start (setup in Glean)

- [ ] Upload `skills/brief-ui.zip` as a skill and attach it to the main agent and to the brief-builder sub-agent.
- [ ] Upload the new `skills/ignore-actions.zip` and `skills/triage-board.zip` (both changed).
- [ ] Paste the main text from `specs/v2/stage-9.md` (it is under the 32,000 character limit).
- [ ] Replace the brief-builder instruction with `skills/brief-builder-rules.txt`.
- [ ] Open the skill board-layout-v2 in Glean and replace every mention of board-widget with brief-ui in chat mode. Its source is not in this repo.
- [ ] Run form inputs, one by one (the Builder Assistant wipes the dropdown defaults on every edit, so set the defaults and the Required switches again by hand after each edit):
  - [ ] MODE has two options only, morning and end-of-day. Default morning.
  - [ ] LOOKBACK_DAYS and READ_DAYS are replaced by one input DAYS with 3, 7, 14. Default 7.
  - [ ] AS_OF_DATE is removed.
  - [ ] FOCUS is removed.
  - [ ] SHOW_COMMITMENTS says it shows or hides the promises you or others made.
  - [ ] SHOW_WAITING_ON_YOU says it shows or hides mail that needs your reply.
- [ ] Confirm the published agent still has its old form and was not changed.

## 1. Run form

- [ ] The form shows no Auto, no Weekly, no AS_OF_DATE, no FOCUS, no LOOKBACK_DAYS, no READ_DAYS.
- [ ] The two SHOW_ descriptions make the difference between Commitments and Waiting on you clear to someone new.

## 2. Chat board looks like the email (client asks 1, 3)

Run once with DELIVERY chat and email, MODE morning. Open the chat board and the email next to each other.

- [ ] The chat board has the same cards, section headings and colours as the email.
- [ ] The same KPI tiles show in the chat board and in the email (kept by decision 2026-11-30, see redesign-24nov-spec.md section 11).
- [ ] The chat board has the link "Open the live board in Glean" and it opens the agent.
- [ ] The email has the button "Open the live board in Glean" and it opens the agent.
- [ ] The chat board adds only: an Ignore button and a tick box on each card, the Ignore selected button, and an Open email link on a card that has one.

## 3. Meeting prep and Commitments (extra ask)

- [ ] Commitments show "Mine" and "Others owe me" as rows with who, what, due and status. An overdue row has an Overdue mark.
- [ ] Meeting prep shows one block per meeting with the title, the time and the prep notes.
- [ ] No row or note shows a literal ** or a leading dash, in chat and in the email.

## 4. Concise email (client ask 2)

- [ ] A card shows one "Updates" line with Original, Latest, More and Also when they exist, instead of four separate rows.
- [ ] The email reads shorter than the last version for the same mailbox.

## 5. Batch Ignore (client ask 4)

- [ ] Tick three different cards and press Ignore selected. Glean shows one approval card, not three.
- [ ] After you approve, the board redraws once. The three cards are gone and the rest are renumbered.
- [ ] The note "Ignored items hidden: 3" shows and the list "Ignored this session" has three rows.
- [ ] Press Undo on one row. Only that card comes back and the note drops by one.
- [ ] Type `Ignore 2,5` in the chat. The result is the same as ticking cards 2 and 5.
- [ ] Type `Ignore 2,99`. Card 2 is ignored and the answer tells you card 99 does not exist.
- [ ] Press the single Ignore button on one card. It still works with one approval.
- [ ] Run the brief again. The ignored mails are not on the new board.

## 6. Inputs behave

- [ ] MODE morning builds the morning board and MODE end-of-day builds the end-of-day board.
- [ ] A run with DAYS 3 finds fewer old mails than a run with DAYS 14 on the same mailbox.
- [ ] With DAYS 7, a mail you already opened 5 days ago still counts and one opened 8 days ago is treated as handled.
- [ ] The date at the top of the board is today's date. There is no way to change it.
- [ ] SHOW_COMMITMENTS no hides the Commitments section. SHOW_WAITING_ON_YOU no hides the Waiting on Your Response section.

## 7. Edge cases

- [ ] An empty mailbox shows "Inbox is clear." with no live-board link and no tiles.
- [ ] A very long subject or a subject with quotes and angle brackets does not break the card or the buttons.
- [ ] If the completeness check refuses the board, the agent fixes the listed rows and draws it. It never falls back to a markdown board.

## 8. Hide the agent's processing messages (client ask 5)

This depends on the builder spike B6. Record the result here.

- [ ] Spike result written in the spec: the mechanism found, or the statement that Auto mode cannot hide these messages.
- [ ] If a mechanism was found: the chat shows no "Show reasoning" or "Show N steps" lines and no tool cards, only the board.
- [ ] If not possible: tell the client that this item is not possible in Auto mode and that everything else shipped.

## 9. Sign-off

- [ ] All lines above are Pass, or each Fail has a note and a decision.
- [ ] After this passes, the old `brief-render.zip` and `board-widget.zip` can be removed from the repo.
