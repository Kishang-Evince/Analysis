# Demo seed plan: a small mailbox with known answers

Goal: one clean demo run where every tile shows a small number the audience can check by eye, and every feature has one card to click.

Run settings for the demo: MODE morning, DAYS 3, INCLUDE_CALENDAR yes, CREATE_DRAFTS yes, DELIVERY chat and email, all SHOW_ yes.
Saved VIP and topics (memory file vip_topics.memory): VIP dana, alice. Topics: pricing sheet, Expense.

## Expected board

| Tile | Count | VIP or topic | Cards |
|---|---|---|---|
| Must do today | 3 | 1 | M1, M2, M3 |
| Waiting on your response | 2 | 1 | Y1, Y2 |
| Waiting on others | 3 | 1 | W1, W2, W3 |
| Review quickly | 1 | 0 | R1 |
| Commitments | 3 | 1 | C1, C2 (mine), C3 (others owe me) |
| Meeting prep | 2 | 1 | E1, E2 |

Left out of this brief: 4 rows (L1 to L4). Reply drafts: 5 (the first five cards).

## Step 1: clean the test mailbox

- Delete all earlier test mail in Inbox, Sent Items and Drafts, so counts are exact.
- Delete earlier test meetings in the next 3 days.
- Leave the saved writing style rows as they are.

## Step 2: inbound mail (sent by the test mailer to the demo mailbox, tag [demo])

| Id | From | Subject | Body (short) | Expected |
|---|---|---|---|---|
| M1 | Dana (VIP) | Pricing sheet for the board call | Can you send the updated pricing sheet today? The board call is tomorrow morning. | Must do today, VIP, topic |
| M2 | Bob | Supplier contract sign-off | Please confirm the 45 day payment terms by end of day today. | Must do today |
| M3 | Carol | Access review overdue | The access review was due yesterday. Can you finish your part today? | Must do today, overdue |
| Y1 | Alice (VIP) | Q3 sheet review | Can you review the Q3 sheet by Thursday? | Waiting on your response, VIP |
| Y2 | Jo | Offsite venue | Which of the two venues works for you? No rush, this week is fine. | Waiting on your response |
| R1 | Sam | Quick look at the FAQ | Might be worth a glance at the FAQ draft when you have a minute. | Review quickly (soft ask) |
| C3 | Bob | Signed NDA | I will share the signed NDA once legal signs it. | Commitments, others owe me, no due date (tied to legal) |
| L1 | Newsletter | Weekly partner insights | Newsletter, no ask. | Left out: No ask |
| L2 | Carol | Thanks for the approval | Thanks, all good. | Left out: Acknowledged |
| L3 | Alice | Automatic reply: Out of office | Out of office until Monday. | Left out: Automated |
| L4 | Jo | Offsite venue (same ask again, same day) | Same ask sent twice. | Left out: Duplicate |

## Step 3: mail the user sends from Outlook (to yopmail test addresses)

| Id | To | Subject | Body (short) | Expected |
|---|---|---|---|---|
| W1 | dana.whitfield.test (VIP) | Budget approval | Can you approve the Q1 budget by Friday? | Waiting on others, VIP |
| W2 | bob.singh.test, carol.reyes.test | Vendor list | Can you both send your vendor lists by Thursday? | Waiting on others, two people listed |
| W3 | vendor.sales.test | Licence quote | Please share the quote for 20 licences. | Waiting on others |
| C1 | dana.whitfield.test (VIP) | Revised forecast | I will send the revised forecast by Friday. | Commitments, mine, VIP, due Friday |
| C2 | alice.morgan.test | Bug list | I will prioritise the bug list once I get it. | Commitments, mine, no due date (tied) |

W2 gets one reply after it is sent: Bob answers "Attached my list." so the card shows Replied: Bob, Waiting: Carol.

## Step 4: meetings (next 3 days, created in Outlook calendar)

| Id | Title | When | Attendees | Expected |
|---|---|---|---|---|
| E1 | Budget sync | Tomorrow 10:00 to 10:30 | dana.whitfield.test | Meeting prep, VIP, related card M1 |
| E2 | Vendor call | Tomorrow 10:30 to 11:00 | vendor.sales.test | Meeting prep, back-to-back alert with E1 |

## Step 5: run and check

Run the agent with the settings above. Check each tile count and note against the table. Then the demo clicks:

1. Click the Waiting on others tile. It jumps to W1 to W3.
2. Open Left out of this brief. Four rows with their labels.
3. Tick Y2 and R1 and press Ignore 2 selected. Tiles recount. Undo them.
4. Open Review draft on M1. Original mail beside the draft.
5. Re-write M1 with "say I will send it by noon". The card shows Rewritten.
6. Open the emailed brief in Outlook. Same tiles, Open in Outlook on each card.

## What can vary

- Review quickly depends on the model reading R1 as a soft ask. If it lands in Waiting on your response, the counts shift by one.
- The run takes about 15 to 25 minutes, so seed at least one hour before the demo and do a dry run.

## Build work

- Test mailer: a new DEMO group with M1 to M3, Y1, Y2, R1, C3, L1 to L4 and the W2 reply.
- Steps 3 and 4 through Outlook web (sent mail and meetings), to yopmail addresses only.
- One dry run, then fix any count that does not match before the demo.
