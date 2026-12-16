# Changes after the 9 Dec demo with Micah (plan)

Status: built and deployed to the Glean draft on 9 Dec 2026 (items 1, 2 and 3, not published). One Thinking-mode board run is still to do. Source: the 9 Dec 2026 V2 demo call.

## Goal

Make V2 simpler for a pilot of people who have never seen it. Micah thinks V2 is releasable and wants to try it himself, then give it to about a dozen new users. These changes remove confusion before that.

## 1. One mode, remove Morning and End-of-day

Why: Micah and the team could not explain the difference, and the report should contain missed replies whenever it runs. Agreed on the call: one mode, full functionality on every run.

What the single mode does: exactly what Morning does today. Full board, overdue items, missed replies, every section the SHOW_ settings leave on.

What goes away:
- The MODE input on the run form and its paragraph in the main instructions (this also frees characters in the instruction budget).
- The End-of-day board: the trimmed board, the "Not overdue" label, the "All clear for the rest of today" text and the end-of-day tile titles.
- The mode key in the board data and its check in the gate (the gate keeps its partial rule for SHOW_ settings and FOCUS).
- The draft step wording "When MODE is end-of-day".

What changes in wording:
- Page title "Morning brief" becomes "Daily brief" (my call).
- Email subject "Daily brief: morning, date" becomes "Daily brief, date".

Work:
- Create a version of the live agent first.
- brief-ui scripts, SKILL and data schema, triage-board SKILL and gate, tests. Remove the end-of-day tests, keep one full-board path.
- Deploy both brief-ui copies (main agent and the email-brief sub-agent).
- Remove MODE from the run form and the main instructions in Glean.
- Old schedules that still send MODE are ignored, so nothing breaks.

Not solved here: running one agent twice a day. That is a Glean question in the support ticket.

## 2. Rename the personal data workbook with a DO NOT DELETE prefix

Why: users could delete the file by accident. Micah asked for the same name with DO NOT DELETE in capitals in front. Decision (user, 2026-12-09): no folder. The folder idea is dropped because the agent tools cannot create a folder or a readme (see probe result below).

New name, in the OneDrive root: "DO NOT DELETE Glean Personal Agent Data.xlsx". Same sheet and ranges as today (Sheet0, A1:B2 lists, D1:E60 style table).

Migration. Existing workbooks sit in the root as "Glean Personal Agent Data.xlsx":
- Each sub-agent looks for the new name first. If it is not there, it uses the old name.
- A new workbook is always created with the new name.
- Nothing is lost for Micah, the user and the test users, and nobody renames by hand. The fallback can be removed after the pilot starts.
- When both exist, the new name wins and the old one is ignored.

Where the name is written: notes-keeper, style-profiler and draft-writer, plus the setup guide. The main agent and skills never name it.

Work: update the three sub-agent texts, check the 32,000 character limit, test with a fresh user (no file), an old-name user and a user with both. Test with a test mailbox first, since the fallback logic is new.

## 3. Setting to show or hide "Left out of this brief"

Why: Micah asked why users should see mail that is already ignored. The user wants an input setting.

New run form input SHOW_LEFT_OUT, yes or no, same style as the other SHOW_ inputs. Default yes (my call: keeps V2 as demoed and shows nothing is lost. Micah can turn it off for the pilot).

When no:
- Chat board: the Left out section and its count are not drawn.
- Email brief: the Left out table and the footer sentence about excluded mail are not drawn.
- The gate still counts every row, so "20 of 20 rows accounted" stays true. Only the display is hidden.
- Cards moved from hidden sections are hidden too, as with the other SHOW_ settings.
- The saved ignore list and the Ignore this session section are not affected.

Work: new input in the run form and main instructions (needs the characters freed by item 1), brief-ui chat and email render, SKILL and schema, tests for both outputs.

## 4. Glean support ticket

Four asks from the call, drafted in the support ticket file. The user sends it.

## Order

1. Create a version of the live agent.
2. Item 1, then item 3, then item 2 (item 1 frees instruction characters that item 3 needs).
3. Run tests, deploy skills, edit Glean instructions and run form.
4. One board run in Thinking mode with the demo seed. Check: no mode input, Daily brief title, Left out hidden when set to no, workbook found in the new folder, and an old-location workbook still used.
5. Publish only when the user says so. Commit only when the user says so.

## Risks

- Fast reasoning mode hides drafts (see the draft plan, later fix). Keep Thinking.
- Removing MODE touches several files. The tests are the safety net.

## Probe result for item 2 (2026-12-09)

Tested in a plain Glean chat with test data. No file was created anywhere.

- Create a OneDrive folder: not possible. No such action exists.
- Create a workbook inside a folder: not possible. The create-workbook action has no folder input, so it can only write to the drive root.
- Create a readme or any text file: not possible. No upload or create-file action exists.
- List files by folder path: the action accepts a folder path. It returned "Folder path 'DO NOT DELETE - Glean TEST' not found in drive 'me'" because the folder did not exist.
- Read a range: needs the workbook item id and sheet id, so it works once the file is found.

Conclusion: the agent cannot create the folder or the readme. New workbooks can only land in the root. So the folder plan (option A with a folder) cannot be fully automatic. Decision: a renamed workbook in the root, "DO NOT DELETE Glean Personal Agent Data.xlsx", with the same fallback to the old name. A folder would need each user to create it and move the file by hand, which the sub-agents could still read through the folder path, but that is a manual step and not recommended.

Second probe (SharePoint actions, 2026-12-09): the SharePoint folder and upload actions need a SharePoint site, not a personal OneDrive, so they cannot make a folder in the user's own OneDrive. The Create Word Doc action has an optional folder path, so it might create a folder with a Word readme in it, but untested. No move or copy action exists, so the workbook still cannot go into a folder. Nothing was created in either probe.

## Follow-up changes and open checks (2026-12-09)

Done after the first test run, in the Glean draft and in the local skills:
- The header sentence "Needs you today ... Start with the first card", the Highlights block and the Highlights step are removed. The header holds the title, the date and the VIP pills.
- The footer summary line is dropped whenever SHOW_LEFT_OUT is no. It stays when SHOW_LEFT_OUT is yes.
- SHOW_LEFT_OUT is the last run-form field, default yes.

Open checks:
- Scan the main agent instructions for sentences glued together or paragraphs merged by the editor edits (look for "." followed directly by a capital letter with no space). The Email Brief text and the board layout skill were scanned and fixed. The main instructions were scanned too: one glued sentence (after "leave on." in the Section text) was split into its own paragraph, and the scan now finds none.
- Check the space before "(yes)" in the SHOW_LEFT_OUT line of the main instructions. It has two spaces after the chip.
- Runs done on 9 Dec 2026 in the draft (Fast mode): SHOW_LEFT_OUT no hid the list but left the footer, which led to the script fix. After the fix, SHOW_LEFT_OUT yes (the default) showed the title, date only header, no Highlights, the Left out list (12) and the footer, and the gate passed 21 of 21. Still to run after the fix: SHOW_LEFT_OUT no, and the received email.
- Run once with SHOW_LEFT_OUT yes and once with no. Check the title, the missing Highlights and header sentence, the footer, the Left out list and the received email.
- Verify in a run that the workbook is found under the new name and under the old name.

## Workbook name: copy instead of fallback (decision 9 Dec 2026)

The client wants the old file name no longer used. Decision: the agent uses only `DO NOT DELETE Glean Personal Agent Data.xlsx`. The agent has no copy or rename action, so notes-keeper and style-profiler copy an old-name workbook once: they read A1:B2 and D1:E60 of the old file, then Create Excel sheet writes 60 rows of 5 cells under the new name. After that the old file is never read or written again and stays in the user's OneDrive until the user deletes it. draft-writer uses the new name only (the board run reads through notes-keeper first, so the copy has happened). If the copy fails the agent answers "Not saved: cannot read the workbook", like any failed read.

To test: old file only (copy happens, entries come back, new file appears), new file only, both files (new wins, old untouched), neither (new file created by the first save).

Copy test and root cause (9 Dec 2026, Preview, old file only in OneDrive root). The first run listed the drive, read both ranges of the old file and called Create Excel sheet. The call ran without an approval step (the card with the View button is only the link to the new file). The trace shows the cause of the bad copy: Create Excel sheet takes a title and a body that is a markdown table, and the model wrote a first line of column letters, `| A | B | C | D | E |`. The first line of the table becomes row 1 of the sheet, so every value moved down one row, A1 read "A" and notes-keeper answered "could not be opened" and then NO LISTS on the next runs. The old file was not changed.

Fix (in the draft): the copy text of notes-keeper and style-profiler now says the first line of the table is row 1 itself, never a line of column letters or names. After the create the agent reads A1:E60 of the new file and compares it with the 60 rows. If a cell differs it repairs the sheet with one Update range on A1:E60 and reads once more. The two older create calls (notes-keeper first save, style-profiler first build) got the same first line rule.

Retest after the fix (9 Dec 2026, Preview, bad file deleted by the user, old file only): notes-keeper listed the drive, read A1:B2 and D1:E60 of the old file, created the new workbook in one Create Excel sheet call, read A1:E60 of the new file back and answered with the user's entries (3 VIP, 2 topics). Compared in the trace: all 60 rows of D:E in the new file equal the old file, A1:B2 holds the labels and entries, column C is empty and A3:B60 is empty. The repair step (Update range) was not needed. No approval step appeared. The old file was not changed.

Quick tests with both files present (9 Dec 2026, Preview): the VIP lookup read A1:B2 of the new file and returned the entries the user had just saved through the agent (the save went to the new file too). "Show my writing style" made style-profiler read D1:E60 of the new file and show the saved style. Neither run touched the old file or called Create Excel sheet.

Full board run (9 Dec 2026, Preview, CREATE_DRAFTS yes, SHOW_LEFT_OUT no, both files present): gate ok 26 of 26 rows, 9 cards, 3 commitments, 2 meeting briefs. The VIP pills show the entries of the new file (dana, bob). The board ends after Meeting prep, with no Left out list and no summary line. The received email (5:37 PM, subject "Daily brief, Dec 9, 2026") has the date only header, no Highlights, no Left out list and no "Inbound:" line. The email of the earlier run with SHOW_LEFT_OUT yes (4:01 PM) has the list and the summary line. Five existing Outlook drafts matched the top five cards, so draft-writer was not called. A chat Re-write of the card 1 draft was done by the main agent itself (Update email message), so it did not call draft-writer either.

Second full board run (9 Dec 2026, Preview, CREATE_DRAFTS yes, SHOW_LEFT_OUT no, two drafts removed by the user): the gate refused once for a name and email mismatch, the agent fixed the rows itself and the second gate passed. draft-writer then matched three existing drafts, created the two missing ones (Access review, Quote options) and, in the trace, read D1:E60 of the new-name workbook (same item as the notes-keeper and style-profiler reads) before creating them. The board shows 5 reply drafts ready. No issue found that needs a fix.

Still to test: the repair step of the copy (only runs when a copy comes out wrong), the copy started by style-profiler (needs the old file only), and neither file (first save creates the new workbook).

## Meeting prep made readable, with importance (9 Dec 2026)

The client found the meeting prep points hard to read. Decision (option B, agreed with the user): the meeting-prep sub-agent writes plain labelled lines per related thread (subject with its match level, a Status sentence, an Open sentence). The gate keeps adding its Alert, On the board and Your promise lines. The brief script now reads those lines and draws one card per meeting.

- Importance is rated by the script from facts only, never by the model: Prepare first (a related card or promise is overdue or due today, or a VIP attends and there is something to read), Worth a look (a VIP, a related email or card, or a clash), Nothing needed. Meetings are sorted by importance, then by calendar order, and the numbers follow the new order.
- The card shows a why sentence, Before the meeting (board items and promises with day badges), Related emails (strong, possible or weak match, Where it stands, Still open) and a Heads-up line. Old free text entries still show as plain notes.
- Chat board and email use the same structure. Sample render checked in a browser for both.
- Tests: brief-ui 185 passing, triage-board 187 passing. Skill zip rebuilt.
- Deployed to the draft: meeting-prep sub-agent text, brief-ui skill files in the main agent and in the Email Brief sub-agent (file hashes match the repo copy).
- Preview run (9 Dec 2026, defaults, CREATE_DRAFTS no): gate ok 28 of 28. The sub-agent wrote the Status and Open lines in plain sentences and the script drew them. Both meetings (Budget sync, Vendor call) show the Prepare first pill, the why sentence, Before the meeting with day badges, Related emails (strong match, Where it stands, Still open) and a Heads-up for the back to back clash. The received email (6:18 PM) matches the chat board.
- Seen in the run, both older than this change: the gate attaches the same three overdue cards to both meetings (the cards share the keyword pricing or the attendee), so both meetings rate Prepare first with the same why sentence. Budget sync has no VIP pill although Dana is a VIP on the board, the Meeting prep tile says VIP or topic 0.

Meeting prep follow-up changes (9 Dec 2026, after the first Preview run):
- VIP and topics are ignored for meetings: no VIP mark on the card, no VIP step in the importance rating. The Meeting prep KPI tile note now reads "Prepare first: N" instead of "VIP or topic: N".
- The why line starts with "Why:" (label muted, reason bold), in chat and email.
- In chat, Before the meeting and Related emails are folds like Review draft (a "+" and "-" link in the card colour), closed at first, each with a count. The email cannot run a fold, so both lists stay open there, with a count in the label.
- Tests: brief-ui 187 passing. Skill zip rebuilt. Deployed to the main agent and the Email Brief copy of brief-ui (file hashes match the repo, the main copy was checked again after a page reload).
- Preview run after these changes (9 Dec 2026, 6:38 PM mail): gate ok 29 of 29. Chat canvas: Why prefix shown, no VIP mark, Before the meeting (4) and Related emails (1) start closed and open on click, tile note reads Prepare first: 2. The received email matches: Why prefix, no VIP, both lists open with counts, Prepare first pills. In the narrow canvas the importance pill wraps to the bottom right of the card. The meeting-prep sub-agent text still says to mark a VIP meeting, the script ignores it now (can be removed from the text).

Before the meeting, sources and wording (9 Dec 2026, after the second Preview run):
- The overdue or due badge is gone. Each item now ends with its due state in brackets, for example "Pricing sheet for the board call with Dana Whitfield (VP) (1 day overdue)" or "(due in 2 days)".
- Each item can carry a "Source" link to the Outlook email it came from (the card's email, or the email a promise was made in). The script looks the link up by the card subject or the promise text. An item with no known link shows no Source link. Chat and email both show it.
- Tests: brief-ui 190 passing. Skill zip rebuilt. Deployed to the main agent and the Email Brief copy (file hashes match the repo).
- Not run yet: a Preview board run to see the Source links in the Glean canvas and the email.

Run with Source links (9 Dec 2026, 6:51 PM mail): gate ok 30 of 30. Before the meeting showed the due state in brackets ("(due today)") and a Source link on every item, and each link opened a different email. The tile read Prepare first: 1.
- Found in this run: the sub-agent wrote the second meeting heading as "VIP | Budget sync [demo] | Wednesday, Dec 9" over two lines. The gate did not match that heading to the calendar event, so the card showed the raw heading as its title and lost its Before the meeting, Heads-up and rating (Worth a look, Why: 1 related email).
- Fix: the gate now reads a "VIP |" or "VIP:" prefix on the heading, rebuilds the heading from the calendar and adds the Alert, On the board and Your promise lines as usual. New test added, triage-board 188 passing. Deployed to the triage-board skill in the draft (file hash matches). Zip rebuilt.
- Not run again after the gate fix.

Run after the gate fix (9 Dec 2026, 7:02 PM mail, main agent and meeting-prep on Thinking, Email Brief on Fast): both meetings came out clean. Budget sync and Vendor call each had a plain title and time, a Why line, Before the meeting with brackets and Source links (Budget sync 4 items including the promise, Vendor call 3), Related emails with Where it stands and Still open, a Heads-up and Prepare first. No "VIP |" heading. The tile read Prepare first: 2. The sub-agent heading format did not drift in this run, so one run does not prove the cause was Fast mode. The gate fix stays as protection.

VIP and topics back on meetings (9 Dec 2026, at the user's request): the Meeting prep card shows a VIP tag and a Topic tag again (a topic tag appears when a saved topic is named in the meeting title, a related email or a note). A VIP meeting with something to read is rated Prepare first, a VIP meeting alone is Worth a look ("A VIP is attending."), and the Meeting prep tile shows "VIP or topic: N" like the other tiles. The gate and the card both read "(VIP)", "VIP:" and "VIP |" in the heading. The meeting-prep sub-agent text now says the first line is "title, time" with "(VIP)" right after the title and never a "|". brief-ui 191 passing, triage-board 188 passing. Deployed to the main brief-ui skill and the Email Brief copy (hashes match), schema doc updated in both, sub-agent text updated. Not run in Preview yet.

Run with VIP and topic tags back (9 Dec 2026, 7:22 PM mail): Budget sync came out with a clean title and time ("Budget sync [demo]" with a VIP tag, Dec 9 10:00 to 10:30), a Why line, Before the meeting (4 items with brackets and Source links, including the promise), Related emails, a Heads-up and Prepare first. Vendor call had no tag (no VIP attendee, no saved topic named in it), Before the meeting (3), a Heads-up and Prepare first. No "VIP |" heading. The Meeting prep tile read "VIP or topic: 1" in the board and in the email. This run also made reply drafts (CREATE_DRAFTS was on in the run form).

Future plan: attach a related card only to the meeting it relates to. Today the gate gives the same overdue cards to every meeting, so each meeting reads Prepare first with the same Why line. A card should attach only when the meeting title, its attendees or its related email thread tie it to that card.

## Run chat link in the brief email (Thu 10 Dec 2026, draft agent, Preview run)

The run reads its own chat id (the artifact id is not readable). The board carries it as chatId and the Glean Agent button of the email opens that run's chat. Without a valid id the button opens the agent page. Deployed to both brief-ui copies in the draft agent. A Preview run wrote chatId, the sent email held the chat link, and the link opened the run chat with the board. Not published. Not tested: a scheduled run, a published run, and whether another user can open the link (the chat must be shared with them).

Published Thu 10 Dec 2026 with a one item release note. Check run of the published agent (DAYS 3, drafts off): gate ok 38 of 38 rows, chatId in board.json equalled the id in the run chat address, and the Glean Agent button of the sent email pointed to that chat. Not tested: a scheduled run, and another user opening the link.

## Deleted drafts and the canvas Refresh button (Thu 10 Dec 2026, draft agent, not published)

Deleted drafts: the board kept a draft on its card after the user deleted it in Outlook, because board.json keeps the draft and every redraw reads the saved list of drafts from the run. A Re-write then showed the deleted draft as Rewritten. Fix: when Update email message fails twice on Re-write, the agent runs render.py with --drop-drafts N. The draft leaves the card and its id goes into goneDrafts, so the saved list cannot bring it back. Assumption not yet seen in Glean: updating a deleted draft fails rather than succeeding quietly.

Canvas Refresh: the Refresh button posts the chat message Refresh. Before the fix the model rebuilt the board itself as an "Interactive Glean Dashboard": info icons on the title and tiles, narrower tiles and Commitments 21 in place of 3. Fix: the skill ignore-actions handles exactly Refresh by redrawing the board from board.json with render.py and writing no HTML, and the main instruction names Redo N and Refresh as commands. Not yet seen: whether Glean's own refresh instructions win over this rule.

Deployed to the draft agent: ignore-actions SKILL.md, brief-ui drafts.py, render.py and SKILL.md in the main copy, drafts.py and render.py in the Email Brief copy, and the main instruction line.

Refresh test, Preview run of 10 Dec (gate ok 27 of 27, 5 drafts): the Refresh rule did not win. The model read Glean's own artifact refresh instructions, called the conversion "mandated" and began writing a refresh_data.py pipeline that rebuilds the data from the mailbox. The turn was stopped before it changed the board. A skill rule cannot override this. Options: build the refreshable structure Glean asks for with a refresh step that only runs render.py on board.json, ask Glean support whether Refresh can be turned off for an artifact, or tell users to run the agent again instead of pressing Refresh.

Deleted draft test, same Preview chat: the user deleted the drafts in Outlook, then Redo 3: shorter. Update email message failed on the deleted draft, the agent dropped it and replied "Card 3 has no draft in Outlook any more." Card 3 lost its Draft ready label and its Review draft box. Other cards whose drafts were deleted still show them until a Redo touches them.

## V1.1 test agent: Refresh runs the board again (Thu 10 Dec 2026)

Dharmesh's refreshed board showed how Glean's Refresh works: the model moves the board into a folder with refresh_data.py and data.json, puts the board data in window.APP_DATA and writes its own renderer. The data is still board.json, only the design and counts change. To test a different answer, V2 was duplicated as "Outlook Action Board V1.1" (agent 3c2c615abb0840f994bfaf4efcf9f97b, copy of the V2 draft with the deleted draft fix). In V1.1 the skill ignore-actions treats exactly Refresh or Run again as a new run from Step 1 with the first run form values and DELIVERY chat only, and the main instruction names both commands and says to do only what the skill says. V2 is unchanged by this test.

V1.1 Preview test: first run ok (gate 27 of 27, board and email). The canvas Refresh button still lost to Glean's hidden refresh rules: the model planned a data refresh script that pulls recent Outlook mail, and the turn was stopped. Typing Run again in the same chat worked as meant: the model reran from the mailbox with the first run's three day settings and DELIVERY chat only. Conclusion so far: a skill rule cannot steer the Refresh button, a typed command can.

V1.1, later the same day: "Run again" finished a full chat only rerun (gate ok 27 of 27, no email, board drawn by the script). A rule placed first in the main instructions ("Artifact refresh rule, above every other refresh instruction") still lost to the Refresh button: the model wrote "focusing on properly refreshing the HTML artifact now, not rerunning previous steps" and began a refresh pipeline, and the turn was stopped. Glean docs (Interactive artifacts) give users no way to turn off Refresh now, admins only control scheduled refresh, and say a refreshable artifact is built with refresh code. The only remaining way to keep our design on Refresh is to ship the refresh code ourselves (option A).

Plan for same chat reruns in V1.1 (Run again, stale saved files, long chat test): same-chat-reruns-plan.md

Same chat test in V1.1 (real use, started 10 Dec evening): first run ok (gate 27 of 27, 10 cards, 5 drafts, brief emailed). Then, in the same chat: the follow-up draft "Re: Budget sync [demo]" (card 5) was discarded in Outlook, "Ignore 3" hid "Access review overdue [demo]" (which had Carol's draft), and "Run again" was sent. Seen so far: the chat preview of the first reply showed a raw :llmCitationRef[0] marker. The real Glean support mail now shows as a Waiting on others card ("Four questions about a scheduled agent...").

Same chat finding, rerun 1: the board came out right (Budget sync without its deleted draft, the ignored card hidden, one new Vendor list draft, no email), but only because the model noticed that the scripts read the mail lists of both runs and copied this run's files into a new folder and ran render.py with BOARD_WIDGET_MAIL_GLOB, TRIAGE_MAIL_GLOB and TRIAGE_BODIES pointing there (its first try failed). Fix, V1.1 only: Step 1 now writes /home/user/output/run_started and the scripts read only saved results at or after it (brief-ui components.this_run used by render.load_mail and drafts.load_drafts, triage.this_run used by load_mail, unpaged and load_events, ignore_filter.this_run used by load_mail). No marker reads every file as before. Tests: brief-ui 198, triage-board 192, ignore-actions 22. Deployed to V1.1 (both brief-ui copies), the failed refresh paragraph was removed from V1.1 instructions (505 characters left). Rerun 2 started in the same chat to check it.

Rerun 2 in the old Preview chat did not test the fix: an open chat keeps the instructions it started with, so its Step 1 had no marker line (run_started was missing) and the model again built its own folders (OUTLOOK_LIST_MESSAGES_RERUN3, BOARD_WIDGET_MAIL_RERUN3) and set TRIAGE_MAIL_GLOB, TRIAGE_BODIES and BOARD_WIDGET_MAIL_GLOB. The same holds for users: after a publish, an open chat keeps the old instructions, only a new run of the agent picks them up. A fresh V1.1 Preview (DAYS 3, drafts on) was started with the marker instructions.

Same chat test in V1.1 with the marker fix (fresh Preview chat, DAYS 3, drafts on): run 1 gate ok 27 of 27, 7 cards, brief emailed, existing drafts reused. In the same chat: the Q3 sheet draft was discarded in Outlook, Ignore 7 hid the FAQ card, then Run again. Result: gate ok 27 of 27, no email, run_started held the run start time, the agent copied no files and set no *_GLOB or TRIAGE_BODIES overrides, the ignored FAQ card stayed hidden, and the deleted Q3 draft was recreated as one new draft (drafts are on and that card had none). The rerun took about 8 minutes, slower than run 1 because the model spent time on its own run boundary checks. Not yet tested: Redo by the new numbering, a third rerun, a long chat.

Same chat test in V1.1, continued: Redo 4: shorter rewrote the right draft (Re: Vendor list, now "Hi Bob and Carol, Please send the vendor lists by Thursday. Thanks, Kishan", checked in Outlook), numbering matched the newest board. A third Run again in the same chat (about 6 minutes) finished with gate ok 27 of 27, no email, no copied folders and no *_GLOB or TRIAGE_BODIES overrides, ignored card still hidden, 6 cards with 4 drafts, each draft opening with its own greeting. After one run, two Run agains, a Redo and an Ignore, nothing slowed down or dropped a rule. Not tested: a longer chat of 6 or more turns, other users opening the same chat. The marker fix and the V1.1 Run again rule are in V1.1 only, V2 is unchanged.

Client mail of 10 Dec 2026 (Micah): wants the brief email to open Glean's main screen, no "open the agent" email, ignore for commitments, and reports two odd-time emails plus no 8 AM brief. Decisions of 11 Dec: commitments ignore first, like the other tiles. Two buttons in the email (Open in chat stays, plus Open Glean main screen). HTML brief in the inbox is parked. The "open the agent" email is for us to check and the user reviews the outcome. The duplicate runs and the missing 8 AM brief need the client's data. Plan: commitments-ignore-and-links-plan.md. Mail to the client for the two schedule points: client-mail-schedule-check.md (draft, the user sends).

Local build of Tasks 1 to 4 of commitments-ignore-and-links-plan.md (11 Dec 2026), tests first, all suites pass (brief-ui 211, ignore-actions 24, triage-board 192). Commitment rows are numbered after the cards (mine, then others owe me, completed rows skipped) so Ignore N and Undo N work on them, the chat board shows a Select box on a row that has a cid (a row without one has a number and no box), render.py drops a row whose conversation has the ignore category on its newest message (hidden count goes up), resolve.py resolves a commitment number to the newest message of its conversation, and the ignore-actions and brief-ui skill text now say so. The brief email has two buttons: Open this run in Glean (chat link, agent page fallback) and Open Glean (Glean main screen). Not deployed and not committed yet: the browser is signed out of Glean, so Task 5 (deploy to the V2 draft, never publish) and Task 6 wait for the user's sign-in.

Deployed Tasks 1 to 4 to the V2 draft (never published): brief-ui main copy (components, render, chat_ui, email_ui, chat.js, chat.css, SKILL.md), the Email Brief copy (components, render, email_ui, chat_ui), ignore-actions (resolve.py, SKILL.md), each checked after reload. User asked for visible numbers on commitment rows like the cards, added and deployed (rank badge before the Select box, plum colour, brief-ui 212 tests). First V2 Preview run: gate ok 27 of 27, 7 cards and 3 commitment rows ("0 of 10 selected"), brief emailed, "Ignore 8" replied Ignored "Bug list [demo]" (a commitment row). Task 6 so far: the user's own scheduled 9:00 run of 11 Dec did deliver its Daily brief email at 9:06 AM, and no Glean agent link email was found in the user's mailbox (only release notes and the support thread). A second V2 Preview run (new chat) is started to check that the ignored commitment stays hidden and that the numbers show.

Commitment card design (user decisions of 11 Dec): the header holds only the number badge and the full name of the person (bold), with the sentence and due date under it and the status pills on the right. No tick box and no initials circle in the header. A card style footer carries "Select to Ignore" (the same tick box as the cards, feeds the Ignore selected bar) and Open in Outlook, and a row without a cid has no tick box. The email rows are unchanged. brief-ui 214 tests, deployed to the V2 draft (main copy chat_ui and chat.css, Email Brief copy chat_ui), never published. Second V2 Preview run showed the ignored Bug list commitment stayed hidden (hidden count 5, "0 of 8 selected"), Ignore 8 hid Bob's NDA promise and Undo 1 restored it. A third run is started to look at the new card design.

Email buttons check (V2 draft run of 11 Dec, brief read in Outlook): both buttons present, Open Glean goes to the Glean main screen, but Open this run in Glean opened the agent page because board.json had no chatId. The run can tell its chat id ("read from the current chat session URL"), the model only skipped writing it, so on 10 Dec it worked and on 11 Dec it did not (model variance). Fix: render.py in chat mode now prints a note on stderr when chatId is missing or invalid, telling the agent to write it and run the command again, and brief-ui SKILL.md Step 9 says to act on that note. brief-ui 217 tests, deployed to the V2 draft (both render.py copies, SKILL.md), never published. A new Preview run is started to confirm the button opens the chat.

V2 draft Preview after the chatId reminder: the brief email of 11 Dec 11:36 AM had Open this run in Glean pointing to the run's own chat (/chat/ plus the 32 character id) and Open Glean pointing to the Glean main screen, so the fix works. Commitment chat cards now show the plain promise as the headline (the name is in the header, so no "Bob:" prefix and no "for Dana" suffix), the email keeps them, brief-ui 218 tests, deployed to the V2 draft (both chat_ui copies), never published.

Feedback round 1 (16 Dec 2026): take the Gate, File and Files created summary out of the chat reply, same hover on commitment cards, remove the Open Glean button from the email. Plan: feedback-round-1-plan.md

Feedback round 1, Tasks 1 and 2 built and deployed to the V2 draft (16 Dec 2026, never published): the commitment card has the card look and the same hover as the cards (a selected card stays selected under the pointer), and the brief email has one button, Open this run in Glean, the Open Glean button and its constant are gone. brief-ui 219 tests. Both brief-ui copies deployed and checked after reopening. A Preview run is started to check the hover and the email and to host the Files created probe (Task 3).

Test mails for the commitment rows (16 Dec 2026): a new group CMT in the test mailer, 17 mails, npm run seed:cmt. Others owe me with an explicit date, no date and overdue (CMT-01 to 03), a card and a commitment in one thread (CMT-04), a promise that is later moved (CMT-05a and b) and one that is later kept (CMT-06a and b), a promise answered in a different thread which is the client's case (CMT-07a and b), a conditional promise and a promise to someone else that must not show (CMT-08, 09), two promises in one mail (CMT-10), vague dates (CMT-11, 12), and two mails where the tester replies from Outlook with an own promise (CMT-M1, M2). Mailer tests 225 passing. Not sent: TEST_RECEIVER in the mailer settings is the demo mailbox, the V2 draft tests run in the user's own mailbox.

CMT test mails sent (16 Dec 2026, 12:20 PM) to the user's Glean mailbox with a one time override (the setting for the demo mailbox is unchanged): 17 sent, 0 failed. Replies from the user's Outlook to yopmail only: Hi Dana, I will send the revised forecast by Friday (12:22 PM) and Hi Bob, I will look into it and get back to you next week (12:23 PM). Outlook put 14 of the new mails in the Other tab, the agent reads the whole inbox folder.

Task 6 finding (the "open the agent" email): Glean itself sends agent notifications from noreply-agents@glean.com with a link to the agent. The user's mailbox holds one: "[Review needed] Your agent Outlook Action Board has been disabled" (Tue 15 Dec 6:40 PM), text "An admin or agent moderator disabled your Glean agent Outlook Action Board due to: Other: V2 of this agent is published a time ago", with a link to the agent and an Unsubscribe link. This is the kind of mail the client calls the email with the link to open the agent, so it is Glean's notification and not our brief. To confirm, the client's sample is still needed.

Feedback round 1 checks on the V2 draft Preview run (16 Dec 2026, 12:27 PM, CMT mails in the mailbox). Hover: the commitment card under the pointer shows the purple border and ring, the card above it shows the plain border, so it matches the cards. Email: the brief holds only Open this run in Glean (run chat link). Files created probe: a file written to /home/user/output is listed, a file written to /home/user/work is not, so moving the working files out of the output folder would stop the Files created list. Probe files deleted.

Commitment cases against the CMT mails (board.json, mine 2, others owe me 10, cards 3): shown correctly: CMT-01 vendor shortlist Dec 18, CMT-02 licence terms no date, CMT-03 audit evidence overdue, CMT-04 agenda Dec 21 plus the venue card, CMT-07 Fabrikam contract still open (the client's case), CMT-11 report next week range, CMT-12 timesheet shortly, own promises with Friday and next week. Correctly left out: CMT-06 deck (kept), CMT-09 promise to someone else. Wrong: CMT-08 the conditional promise (NDA if legal approves) is a commitment row, CMT-10 two promises in one mail (invoice by Friday, contract by Monday) are both missing, CMT-05 the moved contract promise gives two rows (send the signed contract, confirm the new date). These are the triage rules for commitments, a next fix round.

## 16 Dec 2026, feedback round 1 part 2: working files moved, reply lines removed, commitment colour

- Working files (board.json, bodies.json, classified.json, gate_tries.json, redo.json, run_started) now live in /home/user/work. Only action-board.html stays in /home/user/output. Scripts, three skill texts, the data schema, the Email Brief instructions (cp path) and the main instructions (Step 9 and Step 10) are updated and deployed to the V2 draft, each verified after reopening. Tests: brief-ui 223, triage-board 195, ignore-actions 26, with new path tests in each skill.
- The Gate and File sentences are removed from the main instructions, replaced by one rule: no gate result, file list or count line in the reply, and no note or log file.
- Commitments (Mine and Others owe me) use one sea green hue: dark shade #0B6B5D, light shade #D3F2EA in the light theme, #7FE0CB and #133A32 in the dark theme. Tile, section head, card ring, number badge and the email rows follow it. Plum is gone from the chat styles.
- Preview run on the V2 draft (DAYS 3, drafts off): reply has no Gate line, no File line and no Files created list. Board opens and the commitment cards show in sea green. Not checked yet: the received email, and the /home/user/work files listing.
- Old chats keep their old instructions, so only a new run uses the work folder. Open skill zips in the repo are stale until rebuilt.

Plan to replace the Excel sheet with Glean Agent Memory for VIP, topics and writing style: memory-store-plan.md

Pending items from the full test on the new setup: pending-items.md
Chat reply shortened to one line on 16 Dec 2026, because it repeated the board.

Release note for the next publish, for review: release-note-publish-2026-12-16.md

Published on 16 Dec 2026 (evening) with the short note of release-note-publish-2026-12-16.md, model Claude Sonnet 5.5 High, auto-upgrade off, "Activate this agent for me" ticked. The agent page shows the schedule "Every weekday at 9:00am" switched on. Not tested yet: the first scheduled run on this version, and a second user.
