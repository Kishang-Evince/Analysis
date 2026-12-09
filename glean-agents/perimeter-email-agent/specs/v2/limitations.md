# Known limitation: extra artifact in chat

When the brief is emailed, the chat also shows a second card for the email file, next to the board. This is Glean's own Auto mode behavior when a sub-agent produces a file, not something our instructions create or can turn off. Confirmed with Glean's own research and one targeted test (told the sub-agent to never show the file content), which had no effect.

**Decision:** accepted, no support ticket filed. We tried renaming it to "Email Brief" four ways (the sub-agent's own name, the file it renders, telling it never to narrate the file, the HTML page's own title tag), and none changed the card. It still shows "Brief" on screen. No lever is left to try from the agent or skill side; the label is Glean's own fixed name for this artifact type.

# Known limitation: reply drafts cannot be sent from the board

The agent writes reply drafts and shows them on the board, but it cannot send them. The user reads the draft on the board, asks for changes with a note if needed, and sends it from Outlook.

**What the user sees:** each card with a draft shows the original mail beside the draft, a Re-write box for a feedback note, and Edit in Outlook. There is no Send button. Sending happens in Outlook, where the draft already sits in the Drafts folder inside its email thread.

**Why it cannot send (checked 2026-12-08):**

1. The Outlook tools Glean gives this tenant (Microsoft Outlook Extension Actions) have no action that sends an existing draft. The full list, read from Glean on 2026-12-08: Add mail attachment, Create contact, Create email draft, Create a draft reply, Create email rule, Create user message attachment, Delete message, Forward message, Move message to folder, Send email, Update contact, Update email message.
2. Create a draft reply only saves a draft. Nothing is sent.
3. Send email always makes a new mail. It takes only to, subject and body, with no link to the original mail, so the recipient gets a separate mail, not a reply in the thread.
4. Forward message sends at once and stays in the thread, but the mail arrives as "FW:" with the original quoted under it, which reads wrong as a reply.
5. Update email message can change the text of a draft (tested 2026-12-08, line breaks kept), so Re-write works. It cannot send.

**Ways it could be lifted later (not planned):**

- Glean's live Outlook tools page now lists "Reply to Email: Sends a reply directly in an existing Outlook email thread without creating a separate draft." It is not in this tenant yet (not found in the agent's Add tool list on 2026-12-08). A Glean admin would have to refresh the Outlook tool pack, and its input fields would need a test.
- A custom Glean tool that calls Microsoft Graph to send the saved draft. Needs a Microsoft Entra app (Azure admin) and a Glean admin, and two points are unconfirmed by Glean (an empty 202 response as success, the Entra sign-in for a direct Graph tool). Steps are kept in send-draft-tool/setup-steps.md.

**Decision (user, 2026-12-08):** the board only shows the drafts and rewrites them on a feedback note. No Send button, so the agent can never send a mail by mistake.

**Other limits of the drafts on the board:**

- Drafts are made only when CREATE_DRAFTS is yes, and only for the first 5 items of a run.
- The board shows the draft as it was when the board was drawn. A change made in Outlook after that is not shown until the next run or Re-write.
- A Re-write replaces the whole draft text. For a reply draft the quoted original under it must be written back too, or it is lost.
- A scheduled run makes drafts but the brief mail cannot hold the Re-write box. The user rewrites from the board in Glean or edits in Outlook.
- Re-write keeps the user's greeting and sign-off on purpose (user decision, 2026-12-08). A tone note such as "more formal" or "warmer" rewrites the body in that tone, but on a one-line draft there is little to reword, so the change can be small. Content notes (a date, a fact, a thank-you) are applied exactly.
