# Outlook Action Board V2: open cases before release

Status on 4 Dec 2026, after the regression runs of 2, 3 and 4 Dec. Everything below was seen in a real Preview run and the emailed brief, or is named as not covered by a run. Older stage limits are in limitations.md, client items to discuss are in next-goals.md.

What is verified works is listed at the end, so this document stays about what does not.

## 1. Release steps still open

The order of work for the points still open is in pending-fixes-plan.md.

| # | Step | Why it matters |
|---|---|---|
| 1 | Push the branch (all rounds up to the U7 fixes are committed) | The remote does not hold the fixes yet |
| 2 | Publish the Glean draft | Scheduled runs use the published version, which is older |
| 3 | Remove test data: calendar events, reply drafts, the leftover bulk paging mail | They show on boards and in a client demo |

## 2. Cases that are not satisfied

Each row says what happens today, how much it hurts and the fix we would make.

### Brief content

| # | Case | What happens today | Impact | Possible fix |
|---|---|---|---|---|
| C1 | Many asks in the window | Waiting on your response holds 35 to 40 cards | High for daily use, the client already raised density | Agree the lean card with the client first (next goals item 1) |
| C2 | A sent request answered by a reply | The Waiting on others card can show the reply subject with "Re:" (seen on E21-01) | Low, cosmetic | Strip Re: and Fwd: from waiting card subjects in the brief layout script |
| C3 | Labels that readers do not understand | Action, Ownership, Staleness and the left out codes read as internal words | Medium | Label audit with the client (next goals item 2) |
| C4 | Chat link inside the email | The email can only link to the agent page, not to the chat of that run | Medium, blocked by Glean | Feature request to Glean (next goals item 3) |
| C5 | VIP and topic items tile | Resolved. The brief layout script already counts the tile from the tags on the cards, the model count is not used | None | Done |

### Meetings

| # | Case | What happens today | Impact | Possible fix |
|---|---|---|---|---|
| M1 | More than 8 meetings today and next business day | Cap raised from 5 to 8 (Step 8F text fixed on 3 Dec, it still said "each of the 5"). Meetings past 8 show "Not summarized" | Low, by design | Done, deployed. Each extra meeting costs one sub-agent call |
| M2 | A meeting that is not summarized | It carries no alert lines, an overlap shows only inside the other meeting's entry | Low | Add a short "overlaps ..." note to unsummarized lines |
| M3 | A meeting with no attendees | The board check drops prep links that are only other calendar invites | Low | Done. Run on 3 Dec: the New York call (no attendees) had no invite links. A standup prep still linked an old cancellation notice |
| M4 | "for the X" in an ask where X is a purpose, not a deadline ("travel spend for the budget review") | "for", "at", "in", "during" and "after" count as a meeting deadline only when a calendar event matches | Low | Done. Run on 3 Dec: "Q4 travel spend" shows No due date, not Meeting not found |
| M5 | Attendees who share a first name with a card's person | Related cards match by the mail address first, then by full name. A first name alone never links | Low | Done, deployed, unit tested. Not seen in a run yet, it needs a meeting whose attendee shares a first name with a card |
| M6 | Recurring meetings, all-day meetings, meetings in another time zone | Tested 3 Dec. The weekly series shows its Friday occurrence, the all-day event shows "all day", the New York 10:00 call shows 20:30 local. Two small issues: the standup prep links an old "Canceled: Standup" notice, and the New York call lists the Vendor review cards because both titles share "vendor" | Low | Drop cancellation notices from prep links. Accept the shared word match |

### Asks, replies and dates

| # | Case | What happens today | Impact | Possible fix |
|---|---|---|---|---|
| A1 | An ask with no asking words ("The API team is waiting on the mockups") | The script now sees waiting on, blocked on and still need as asks. A worked example was added | Low | Done. The 4 Dec 12:05 run missed the mail (it reached Outlook after the run read the mailbox). The 12:27 run passed: card "Send the mockups to the API team", confidence Medium |
| A2 | An unrelated date in a mail ("the migration finished on Sunday") | A sentence that tells past news is no longer counted as dated. A worked example was added | Low | Done. Run on 4 Dec passed: "Rollback plan" card "Approve the rollback plan", Due: No due date |
| A3 | A short reply that mixes thanks with an answer ("Thanks, approved") | An answer word (approved, done, signed, attached, yes, no) makes it an answer. A worked example was added | Low | Done, replaced on 3 Dec by an acknowledgement check that reads the request. "Yes, I will." to a send request stays an acknowledgement |
| A4 | A prep line that contains "I'm" as real content | The gate's working note filter drops it | Very low | Narrow the filter to lines that describe the lookup |
| A5 | Wording differs from run to run (due ranges, which related cards are listed, "tied to" wording) | The gate stops wrong answers, but text is not identical between runs | Low | Accept, it is model output |
| A6 | Topics tagged by meaning | The model can tag loosely ("pricing memo" as pricing sheet) | Low, the client chose meaning over strict | Save more exact topic phrases if precision matters |

### Running and testing

| # | Case | What happens today | Impact | Possible fix |
|---|---|---|---|---|
| R1 | Run time and cost | 18 to 20 minutes and about 10 credits per run in Thinking mode | Medium for frequent runs | Try the default reasoning mode once and compare accuracy |
| R2 | Test replies to requests sent from Outlook | The mailer threads them only after the Message-IDs are copied into its request list by hand | Test only | Read the IDs automatically through the Glean chat before sending replies |
| R3 | Calendar test events | The mailer cannot create events or cancellations, they are made in Outlook or Google Calendar by hand, and deleting them needs the user | Test only | Keep a small fixed calendar script for testers |
| R4 | "Mailbox window truncated" note | It appeared once in a run where the paging check did not refuse | Low | Check that run's page counts when it repeats |
| R5 | Personal schedules made with Set schedule | Not visible from the builder, only the default schedule (08:00 weekdays) was checked | Low | Each user checks their own schedule after publishing |

## 3. Cases tested in the last round (U1 to U7)

These worked in earlier stages but no run since the last changes covered them. All seven were run on 3 and 4 Dec, each row says what failed, the fix and the final result. One part stays untested: Sent Items past 100 messages (U4).

| # | Area | Case |
|---|---|---|
| U1 | Modes | End-of-day run. Tested 3 Dec in three runs. Fixed: Commitments and Meeting prep showed, the header said Must do today, due-today cards slipped in (the brief layout script now keeps only past-due cards and sent asks of 4 days or more), table row labels showed in left-out reasons. Open: the count line calls held-back asks noise, an attendance ask for a meeting that already passed may be left out |
| U2 | Settings | A SHOW_ setting of no (partial board), DELIVERY chat only, CREATE_DRAFTS yes (reply drafts). Tested 3 Dec in one run. Passed: chat only sent no brief, Review quickly hidden, five reply drafts to the senders of the top five cards. Failed then fixed: Commitments showed with SHOW_COMMITMENTS no (board.json now has a hide list the brief layout script enforces, rerun confirmed it gone), citation tags in meeting prep (rerun confirmed gone), the sub-agent's working notes in meeting prep (filter widened after the rerun, not yet rerun). Note: one draft states a decision ("I approve the Denver travel request") |
| U3 | Ignore | Ignore N, Ignore selected and Undo N on the new board. Tested 3 Dec, all passed: Ignore 2 removed Travel approval and its duplicate (tiles 11 to 10), Ignore selected removed two ticked cards at once and the agent marked their mail, Undo 1 restored Travel approval (tiles back to 11, 54 cards). Left marked as ignored in the test mailbox: Project discussion notes, Design review mockups |
| U4 | Paging | More than 100 read or 100 sent messages in the window. Read inbox tested 3 Dec: 80 bulk asks added and the whole inbox marked read, the gate accounted 169 of 169 rows (both pages) with no truncation note. Sent Items past 100 not tested (needs about 100 mails sent from Outlook). The 80 bulk mails were then moved to Deleted Items |
| U5 | Replies | Out of office replies and delivery failures on sent requests, a reply only from a Cc person, reply all. Tested 3 Dec. Passed: reply all (Bob replied, Alice and Carol still waiting), a Cc only reply keeps the request open ("Answered by Bob Singh"). Failed then fixed: the out of office and delivery failure requests were left out as "no live response path" (the triage table now marks automatic replies and the gate treats them as no reply, and the gate no longer calls a sent request's card noise when its thread holds an automatic reply), a request with every recipient replied still had a card ("Waiting: none", the brief layout script now moves it to the left out list). Rerun passed: out of office card reads "Out of office until Dec 7, 2026. Delegate: Bob Singh", the delivery failure request has its card (its responses line was not read), E18-04 is gone, E21-01 reads "Replied: none. Waiting: Alice Morgan". Open: the Cc only card does not name Alice as still waiting |
| U6 | Languages | Asks in languages other than English, German, French and Spanish. Tested 3 Dec with Italian, Portuguese, Dutch, Hindi and Japanese asks and an Italian no action decoy: all five asks got a card with the right ask, the decoy was left out. The triage table now knows asks in these languages. Failed then fixed: every foreign card read "No due date (tied to: Friday)" because the date check knew only English, German, French and Spanish day words, it now knows Italian, Portuguese, Dutch, Hindi and Japanese day words and today or tomorrow. Rerun passed: Dutch and Portuguese due Dec 3 (today), Italian, Hindi and Japanese due Dec 4 (Friday), decoy left out. Open: the Weekly ops standup prep linked the Italian decoy as a low confidence recency match |
| U7 | Real mailboxes | Only test personas were used, real colleagues with display names and long threads were not. Tested 3 Dec with a group request to four real mailboxes, two short replies ("Yes, I will.", "Yes") with disclaimers and outside sender banners, and a follow up to one person. First run passed display names and the promise, failed two ways, both fixed: a "Yes" reply counted as an answer (acknowledgement check now reads the request), one conversation had two cards (the gate now allows one card per conversation). Rerun (7:06 PM brief): one card, "Yes" replies no longer count as answers. Then fixed and rerun (7:24 PM brief): the triage row now covers every asking sent message of a conversation (one card "Send Q1 vendor costs by Monday", "Replied: none. Waiting: Kishan Evince 002, Kishan Patel, Dharmesh Patt, Nirali Vaishnani"), display names come from the thread (no "Kanji Yadav"). Then fixed: KEPT on an inbound promise needs a later message from the person who promised, and the gate refuses a card that lists someone who only acknowledged under Replied. Final run (Dec 4, 10:40 AM brief, gate ok 117 of 117) passed: one card "Replied: none. Waiting: Kishan Evince 002, Kishan Patel, Dharmesh Patt, Nirali Vaishnani", Commitments has "Kishan Patel promised you, Send the Q1 vendor costs". Then fixed (Dec 4): a promise answering your dated request may not say No due date, it may not be marked NOPROMISE while nobody followed it up (the agent did that once to avoid the date rule, seen as "I1 NOPROMISE" in the gate summary), and every To recipient without a real reply must be named under Waiting. Final run (11:22 AM brief, gate ok 117 of 117): "Kishan Patel promised you, Send the Q1 vendor costs, Due Monday", E17-03 "Answered by Bob Singh. Waiting: Alice Morgan." Cosmetic items then fixed and verified on 4 Dec (1:14 PM brief, gate ok 119 of 119): the due reads "December 7, 2026 (Mon)" (the gate refuses a bare weekday, its first date pattern was too narrow and refused one board, then widened), names under Replied and Waiting match the card recipients, no "Re:" in Waiting on others subjects, commitment rows in the chat board show their text on full lines (checked on a rendered sample at the chat panel width) |

## 4. Test data left in the test mailbox

Cleaned on 4 Dec 2026 after the function check: the five reply drafts of run A2, every test calendar event (Mon 7 Dec set, Weekly ops standup series, Quarter planning day, Vendor call New York) all test mail in the Inbox and everything in Sent Items were removed (moved to Deleted Items). Still there: the agent's own daily briefs and the user's own Google invites (Budget sync, Project discussion, Vendor review). A new round of tests needs the test mailer to send its scenarios again, the Outlook requests sent again (their Message-IDs in the mailer request list are stale, reload them with npm run ids) and new calendar events.

## 5. Verified in runs on 2, 3 and 4 Dec

- Asks: wording kinds, subject only asks, decoys (no action needed, sign off offers, rhetorical questions, asks to someone else), withdrawals.
- Full text check for cut off previews.
- Promises: kept, withdrawn, made to someone else, promises that wait on an event.
- Due dates backed by the mail, meeting deadlines that follow the calendar (one match, several, none, cancelled).
- Duplicates only from the same sender, due today cards in Must do today, cards sorted by due date with VIP and topic breaking ties.
- VIP strict to the saved list, topics by meaning.
- Paging of a full unread page.
- Waiting on others: per recipient replies, acknowledgements keep a request open, answers close it, withdrawn asks, the Responses line.
- Meeting prep: clean titles, overlap, back to back and nothing to prep alerts, related cards ranked by subject first, the sub-agent's working notes removed.
- A board the gate refuses is never drawn or emailed, and the refused rows are listed.
- End-of-day brief: only past-due Must do cards and sent asks waiting 4 days or more, no Commitments or Meeting prep, held-back mail listed as Not overdue.
- Settings: sections hidden by a SHOW_ setting of no, chat only sends no email, reply drafts to the senders on the thread.
- Ignore N, Ignore selected and Undo N, with the tiles and card count updating.
- Paging of the read inbox past 100 messages.
- Out of office replies and delivery failures keep a request waiting, reply all, a reply only from a Cc person.
- Asks and due dates in Italian, Portuguese, Dutch, Hindi and Japanese.
- Real mailboxes: display names from the thread, one card for a group request, acknowledgements never counted as replies, a promise to your request keeps its full date.
- Asks with no asking words, and a past date that is not a due date.
- The board check refuses a board with an acknowledgement listed as a reply, two cards for one conversation, a recipient left out of Waiting, a dismissed open promise, a bare weekday due or a name spelled two ways.
