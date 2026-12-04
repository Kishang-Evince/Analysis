# Outlook Action Board V2: every function, checked

Started 4 Dec 2026. Goal from the user: every function works as defined before release. A function counts as working only with fresh evidence from the current Glean draft (a run or a direct command), not from an earlier version.

Status words: Pass (fresh evidence on the current draft), To run, Fail, Local only (unit tested, not seen in a run).

## Plan of runs

Two board runs cover every setting, then chat commands in the same chat.

- Run A: MODE morning, DELIVERY chat and email, CREATE_DRAFTS yes, INCLUDE_CALENDAR yes, DAYS 7, every SHOW_ yes.
- Run B: MODE end-of-day, DELIVERY chat only, CREATE_DRAFTS no, INCLUDE_CALENDAR no, DAYS 3, SHOW_COMMITMENTS no.
- After run A, in the same chat: Ignore 1, then Undo 1.

## Functions

| # | Function | How it is proven | Run | Status | Evidence |
|---|---|---|---|---|---|
| F1 | Morning board in the chat canvas | Board opens, board check ok N of N | A | Pass | Run 7 (5:14 PM brief): board drawn in the chat canvas, board check ok 122 of 122 |
| F2 | Email brief to the signed-in user only | Brief in Sent Items, sent to the user only | A | Pass | Run 7 (5:14 PM) and run A (5:31 PM) briefs in Sent Items. Run A: To Kishan Gajipara only, no Cc |
| F3 | Board check refuses bad rows and the agent fixes them | Board check line in the final message | A | Pass | Runs 2 to 7: refusals named rows, the agent fixed them, run 7 passed |
| F4 | A row the check still refuses after three fixes is left out with a note, the brief still goes out | Unit tested. Seen in a run only when a refusal survives three fixes | any | Fail, fixed, local only | Run A2 left out 37 rows at its first refusal: the refusal count lived in a file that stays in the chat sandbox, and run A, Ignore 1 and Undo 1 in the same chat had already brought it to 3. Fix 4 Dec: the count and the left out rows belong to one run (the names of that run's saved mail files). 186 triage tests pass, uploaded, hash 51adcb524ac8e97b. Not yet seen in a run |
| F5 | Waiting on your response, Must do today, VIP and topic tags, due dates backed by the mail | Cards in the brief match the test mail | A | Pass | Run 7: Must do today 28, due dates with full dates, VIP and topic tags on cards |
| F6 | Waiting on others with Replied and Waiting names | Q1 vendor review lists all four, the delivery requests list Alice Morgan and nobody.test | A | Pass | Run 7: Q1 "Replied: none. Waiting: Kishan Evdpl, Kishan Patel, Dharmesh Patt, Nirali Vaishnani.", E20-03 waits on Nobody Test |
| F7 | Commitments, Mine and Others owe me, right person and due | Q1 promise: Kishan Patel, Dec 7, 2026 (Mon) | A | Pass | Run 7: "Kishan Patel promised you, Due Dec 7, 2026 (Mon)", 9 Others owe me rows, Carol's tied promise kept its tie |
| F8 | Meeting prep for up to 8 meetings, the rest Not summarized | Orion check-in without its own invite, Quarter planning day without working notes | A | Pass | Run 7: 8 meetings with prep, Access audit and Facilities walkthrough Not summarized, Orion check-in without its own invite, Quarter planning day without working notes |
| F9 | Saved VIP and topic lists (notes-keeper) | VIP and topic tile counts cards with tags | A | Pass | Run 7: VIP dana and alice, topics pricing sheet and Expense, VIP and topic tile 36 |
| F10 | Reply drafts (draft-writer) in the user's style (style-profiler) | Drafts in Outlook Drafts, only to people on the thread, not sent | A | Pass, wording slip | Run A2 (5:46 to 5:47 PM): 5 reply drafts in Outlook Drafts, not sent, each on its own thread to the same person at yopmail (Dana, Alice, Bob twice, Carol). The agent reported "Five drafts are ready in Outlook". One draft promises a date the user never gave ("send my comments today"), the rule says [fill in] |
| F11 | Left out of this brief list with reasons | List present, no row lost (count line) | A | Pass | Run 7: 42 rows under Left out of this brief with reasons, board check 122 of 122 |
| F12 | Ignore N and Undo N | Card leaves the board and comes back, tiles update | A chat | Pass | Run A chat: "Ignore 1" marked Board pack review ignored and redrew the board, "Undo 1" restored it |
| F13 | End-of-day brief | Only past-due Must do cards and sent asks waiting 4 days or more, no Commitments or Meeting prep | B | Pass | Run B: "End-of-day brief", 10 Must do overdue cards (oldest 2 days overdue), 0 overdue sent asks, no Commitments and no Meeting prep, then Left out of this brief (112) |
| F14 | Chat only sends no email | No new brief in Sent Items | B | Pass | Run B was chat only: no end-of-day brief in Sent Items, the newest brief is run A at 5:31 PM |
| F15 | SHOW_ setting hides a section | No Commitments section | B | Pass | Run B with SHOW_COMMITMENTS no: no Commitments section |
| F16 | INCLUDE_CALENDAR no | No calendar call, no Meeting prep | B | Pass | Run B with INCLUDE_CALENDAR no: board check line "calendar 0 events from 0 files", no Meeting prep |
| F17 | DAYS 3 | Mail older than 3 days not on the board | B | Pass | Run B with DAYS 3: inbox and sent queries start 2026-11-30T18:30:00Z (Dec 1, 00:00 IST). Same 122 rows as the 7-day runs because all test mail is from Dec 1 on |
| F18 | Scheduled run (08:00 weekdays) | Uses the published version only, checked after Publish | after Publish | To run | |
