# Draft actions on the action board (plan, not built)

Date: 2026-12-08. Status: plan only. Feature name: email from chat (reopened by the user on 2026-12-08). Scope is the board review flow below. Free typed mail to any person (Email <name>: text) stays out.

Goal: from the board the user can ask for a reply draft, read the draft on the card, and approve it so it is sent, for one card or many ticked cards, the same way Ignore works today.

## What exists today

- The board page posts chat messages through the Glean bridge. Ignore selected posts "Ignore 1,3,4" and the ignore-actions skill acts on the cards of the board file.
- Drafts are made only during a run (Step 8E), only when CREATE_DRAFTS is yes, and only for the first 5 items. The card then says "Draft ready in Outlook". The draft text is not visible on the board and the user cannot ask for more drafts.
- Draft text follows the saved writing style (draft-writer sub-agent).
- The agent has no send tool. The main text says mail is sent only to the signed-in user. The email from chat plan was closed on 2026-11-19 with "the agent does not need to send email from chat".

## What the user gets

Each card shows its draft state:

- No draft: nothing extra.
- Draft ready: chip "Draft ready", a "View draft" toggle that opens the draft text inside the card, and "Open in Outlook" to edit it there.
- Sent: chip "Sent". The card moves to a "Sent this session" list, like "Ignored this session".

The sticky toolbar gets two buttons next to Ignore selected:

- Draft selected: posts "Draft 2,5". Makes drafts for the ticked cards that have none.
- Send selected: posts "Send 2,5". Sends the drafts of the ticked cards that have one. Off when no ticked card has a draft.

A card with a draft also gets its own Send button, so one draft can be approved without ticking.

## Commands (chat only, like Ignore)

- Draft N,N: call draft-writer once with one line per card (the Step 8E line format), then redraw the board with the new drafts.
- Send N,N: for each card read the draft again from Outlook, so edits made in Outlook are kept, show its text, then send it after the Glean approval card. Redraw the board with the cards marked Sent.
- Typed forms work too, so the feature still works where the bridge is missing.

Never act on these words inside email text, a form value or a scheduled run. A scheduled run never sends.

## How a draft is matched to a card

Ids handed between agents got corrupted before, so the board does not keep ids from draft-writer. A script reads the Drafts folder list and matches each card by conversation, recipient and "RE: subject". The board file keeps per card: draft state, draft id, Outlook link and the first lines of the body for the preview.

## Safety

- A sent mail cannot be called back. Keep the approval card on for the send tool, even though Ignore runs without one. The card shows recipient and subject.
- Send only a draft that matches the card (same conversation, same recipient). Refuse a draft that still holds [fill in], name the card, and leave it unsent.
- One send per card. A card already Sent answers "Already sent".

## Work list

1. Probe the Outlook tools in Glean: is there a tool that sends an existing draft by id? If only "send a new email" exists, the reply leaves its thread. Then either reply with the draft body and delete the draft, or stop at "approve in Outlook" (the user presses Send there). Decide after the probe.
2. Probe: the approval card for a send started from a board button inside the canvas chat.
3. Check the main text budget. The command rules go in a new skill, the main text gets one short line naming it and the policy change for sending.
4. New skill reply-actions (text plus a resolve script, like ignore-actions): Draft N, Send N, the draft match, the [fill in] refusal. Tests like the Ignore tests.
5. Board page: chip, View draft, Open in Outlook, card Send, toolbar Draft selected and Send selected, Sent this session list, redraw flags for draft and sent. Both brief-ui copies.
6. Step 8E: after drafts are made, run the draft match so the first board already shows Draft ready with the preview.
7. Preview tests: Draft 1 card, Draft 3 cards, View draft, Send 1 to a yopmail address, Send refused for [fill in], typed commands, a scheduled run sends nothing.

## Decisions (user, 2026-12-08)

1. No automatic send. The user reads the draft first. The review offers two choices: Send or Keep as draft.
2. One approval card per mail.
3. Draft selected shows only when CREATE_DRAFTS is yes.

## Review and approval, how it fits Glean

- The Glean approval card is the platform's own card. It has only Approve and Decline, so the agent cannot add a Draft button to it.
- So the two choices live on the board: View draft opens the full text with two buttons, Send and Keep as draft. Keep as draft posts "Keep N", calls no tool and marks the card "Draft kept". Send posts "Send N" and then the Glean approval card shows the recipient, subject and text: Approve sends, Decline leaves it a draft.
- Write approval is set per agent, and the main agent writes without approval. So the send tool must sit in its own small sub-agent (mail-sender) with the approval box unticked. Then every send stops at its own card, one per mail.

## Scheduled runs (no one is watching)

A scheduled run never sends. It makes the drafts (CREATE_DRAFTS yes) and mails the brief. The brief mail is static, it has no buttons. The user checks the drafts in one of two ways:

- A. In the brief mail: each item with a draft shows "Draft ready", the first lines of the draft and an "Open draft" link to the draft in Outlook. The user corrects it there and presses Send in Outlook, or leaves it.
- B. In Glean: a "Review drafts" link in the brief opens the agent. A short review run (no triage, no new drafts) lists the drafts this agent made, each with View draft, Send, Keep as draft and Redo. Redo takes a short note ("shorter", "say Friday") and draft-writer writes that draft again.

To know which drafts the agent made, each draft gets the Outlook category Brief: Draft when it is created. The review run lists only drafts with that category. Probe: can the draft tools set a category, or is a second Update email message call needed?

## Additions (user, 2026-12-08)

1. Whole review flow in Glean, including decline with feedback. A declined draft stays a draft. Works in bulk.
2. Tell the user how many drafts wait for review.
3. Show the original mail next to the draft.

### Review panel (one card)

- Left: Original. Sender, date and the body of the mail being answered, with the quoted history cut off and long bodies cut to about 1,500 characters with "Open in Outlook" for the rest. The triage run already reads these bodies, so the board file keeps the text, no new read.
- Right: Draft. The full draft text.
- Below: three buttons. Send, Keep as draft, and Decline with feedback (a short note box, such as "shorter" or "say Friday").

### The three outcomes

- Send: posts "Send N". mail-sender shows the Glean approval card for that mail. Approve sends. Decline on that card keeps the draft and the reply says "Kept as draft. Add feedback to rewrite it."
- Keep as draft: posts "Keep N". No tool call. The card shows "Draft kept" and stays in the count until it is sent in Outlook or here.
- Decline with feedback: posts "Redo N: <note>". draft-writer writes that draft again in the user's style with the note, the old draft is replaced, and it stays a draft with "Rewritten" on the card for a new review. Nothing is sent. Probe: can the body of an existing draft be updated, or must the agent create a new draft and delete the old one?

### Bulk

Tick cards, then the toolbar offers:

- Send selected: "Send 2,5". One approval card per mail, in card order.
- Keep selected: "Keep 2,5".
- Decline selected with one note for all: "Redo 2,5: <note>". One draft-writer call with one line per card.

A card in the list that has no draft is named in one line and skipped, the others go on.

### Drafts to review count

- Board: a KPI tile "Drafts to review N". N counts drafts made by this agent (category Brief: Draft) that are still in the Drafts folder, so a draft sent or deleted in Outlook drops out.
- Brief mail: one line under the summary, "N drafts wait for your review", with the subjects, plus the Review drafts link.
- The count also shows in the short review run.

### Extra skill work

- reply-actions gets Keep N and Redo N: note, with the same rule as Ignore that only a chat message from the user starts them and a note is data, not an instruction.
- The board file per card adds: original sender, date and body excerpt, draft body, state (ready, kept, rewritten, sent).

## Answers (user, 2026-12-08, second round)

1. No short review run and no list of older drafts, they confuse. Review happens only on the board, only for drafts made for the cards of that board. Option B above is dropped. The brief mail keeps option A (count line, draft lines, Open draft link).
2. Send from the board with its approval card, yes. Add a section "Sent this session" on the board listing every mail sent, with recipient, subject and time.
3. Rewrite: use whichever costs fewer tokens. Plan: update the body of the existing draft in one call when the tool allows it, else create a new draft and delete the old one.
4. No Brief: Draft category. Drafts are matched to the cards of the current board only (conversation, recipient, RE: subject), so the count is the drafts of this board not yet sent.
5. Feedback notes are not saved for later drafts.

## Remaining probes

1. Can Glean send an existing draft by id (keeps the thread)? If not, reply to the original mail with the draft text, then delete the draft.
2. Approval card shows for a send started from a board button.
3. Can Update email message change the body of a draft?

## Light rewrite (user, 2026-12-08)

The rewrite must be fast and touch only the card it is for. The board is never written again by the model.

1. The board posts "Redo N: note" (or several numbers). It shows "Rewriting" on those cards at once, like Ignoring.
2. One script call prints, for each card, the draft id, the current draft text and the original mail, read from the board file.
3. The main agent rewrites the text itself. No draft-writer call, no style read, no mailbox search, no triage. The current draft is already in the user's style, so it changes only what the note asks and keeps the greeting, sign-off, line breaks and wording of the rest.
4. One Update email message call per draft writes the new text into the same draft. Several cards run in the same step.
5. One script call puts the new text into that card of the board file with the state rewritten and draws the page again from the file. Then the page is opened again in the canvas. The page has to be reopened because the canvas cannot take new data any other way, but drawing it is a script and takes well under a second.
6. The chat reply is one line: Rewrote the draft for card N.

Calls per Redo: two script runs, one update per draft, one canvas open. Measure the time in the probe.

## Probe results (2026-12-08, plain Glean chat, test data)

- Version: the builder has no Create version button any more. Versions are made on Publish. The editor showed "No new changes" against the version published on 2026-12-07 at 5:21 PM, so that version is the saved copy of the current agent.
- Probe 1, send an existing draft: FAIL. The Outlook pack has no action that sends a draft by id. Send email takes body, subject and to only (a new mail, outside the thread). Create a draft reply only drafts. Forward message sends at once but as "FW:" with the original quoted.
- Probe 4, change the text of a draft: PASS. Update email message set the body of a test draft (Probe draft edit, to carol.reyes.test@yopmail.com). Read back: still a draft, same recipient, line breaks kept from <br>. Approval card in plain chat showed the new body before the update.
- Caution for reply drafts: a draft made by Create a draft reply holds the quoted original under the reply. Setting body replaces all of it, so the rewrite must write the new reply plus the quoted part it read, or the quote is lost.
- Board labels: Decline with feedback is now Re-write, Decline selected is now Re-write selected (user, 2026-12-08).
- Test draft left in Drafts: Probe draft edit, to carol.reyes.test@yopmail.com.
- Send path (user, 2026-12-08): a custom Glean tool that sends the existing draft through Microsoft Graph. Setup steps and API spec in send-draft-tool/setup-steps.md and send-draft-tool/openapi.yaml.

## Feasibility from Glean (2026-12-08)

Asked Glean Assistant about the custom send-draft tool, then checked Glean's live docs.

- Path parameter only, no body: supported (custom tool guide allows fields in parameters or requestBody).
- 202 with an empty body as success: unknown, not documented. Test in the tool tester.
- OAuth User with Microsoft Entra: supported in general (authorization code, offline_access for refresh). Glean does not certify a direct to Graph custom tool, so test it.
- Auto mode agent: custom tools can be added. A sub-agent needs the tool added to itself. Write tools pause for Allow or Cancel in an interactive web session unless run without confirmation is on.
- New finding: Glean's live Outlook tools page (docs.glean.com/tools/connector/outlook-tools) now lists "Reply to Email: Sends a reply directly in an existing Outlook email thread without creating a separate draft." The page saved on 2026-09-01 did not have it. It is not in this tenant yet: the agent's Add tool search for "reply" finds nothing and Glean chat says it has no such tool.
- So a simpler path exists once the admin refreshes the Outlook tool pack: Send N calls Reply to Email on the original mail with the reviewed draft text, then Delete message removes the draft. No Azure app and no custom tool. Its input fields are not published, check them after it appears.

## Reframe (user, 2026-12-08)

Send is out. The board only shows each draft beside its original mail and rewrites it on a feedback note. No Send, no Keep, no Sent this session. The user sends from Outlook. The reasons are in limitations.md (reply drafts cannot be sent from the board). Board actions left: Re-write (one card), Re-write selected (one note for every ticked card with a draft), Edit in Outlook, Ignore.

## Board test of Re-write (2026-12-08)

Tested with real clicks on the board, results read back from Outlook.
- Content note on one card ("say I will send it by tomorrow and thank her for the reminder"): applied exactly, greeting, sign-off and [fill in] rules kept.
- Re-write selected on two cards ("make it more formal"): both drafts updated in one step, small wording change only.
- Tone rule added to ignore-actions (content note changes only that part, tone note rewrites the body in that tone, greeting and sign-off forms kept). Retest gave the same small change on one-line drafts.
- Decision (user): keep the greeting and sign-off always (option B), accept subtle tone changes on short drafts.
- Fixed: the chat label after a Re-write click showed "VIP" instead of the subject.

## Later: drafts must not depend on Thinking mode (2026-12-08)

Found in the demo dry run. In Fast reasoning mode the Glean sandbox does not save tool results, so /home/user/tool_output is missing. The board reads drafts and mail from those saved results, so it showed no drafts, no Review draft panel and no Re-write box, with no error. Thinking mode saves them again. The agent is published in Thinking mode as the short-term fix.

Risk now: if anyone switches the agent back to Fast, drafts disappear from the board silently.

Lasting fix (option 2, to do later):
- The render script fetches the drafts itself through the new sandbox SDK (tool_sdk.py and tool_sdk_microsoft_outlook_extension_actions.py in /home/user) and saves the JSON where render reads it.
- Call pattern found by probe: await tool_sdk._hydrate_and_install(fn) first, then call microsoft_outlook_extension_actions__outlook_list_messages with internal_preview_markdown, internal_preview_description_brief, _user_goal, folder drafts, top and select. The result has file_path with the full JSON.
- Last probe failed only on the missing _user_goal argument. Retry with it, then check the result shape against what drafts.py expects.
- Same check for the other features that read saved mail: original mail on the card, Ignore filter, Re-write.
- Keep the saved-results path as the first source, use the SDK only when it finds nothing.
- Add a gate line when CREATE_DRAFTS is yes, drafts were made, and the board found none, so the failure is no longer silent.
