# Release note for the publish of the Outlook Action Board V2 (draft of 16 Dec 2026, for review)

Approved by the user and published on 16 Dec 2026 with the short version.

## Short version for the publish box (limit 500 characters)

What's new for you
1. Ignore commitments: tick Select to Ignore or type Ignore 12. Undo brings them back.
2. Your VIPs, topics and writing style are saved in the agent's memory. Say "add Dana as a VIP" or "learn my writing style". Anything saved before is gone, add it again.
3. Re-write, Ignore and Undo work in later messages.
4. The chat reply is one line and a failed draft is tried again.
5. The brief email has one button, Open this run in Glean.

## Full note

### What is new for you

1. **You can ignore commitments.** Every promise under Commitments has a number and a "Select to Ignore" box, like the cards. Click the Commitments heading to tick all of them, or type "Ignore 12". An ignored promise stays hidden on later runs. "Undo 12" brings it back. Use it when you answered a promise in a different thread.
2. **Commitment cards look like the other cards.** Name at the top, status tag, and a footer with "Select to Ignore" and "Open in Outlook". Promises you made have a darker green number, promises owed to you a lighter one. The border takes its colour when you point at a card.
3. **Your VIPs, topics and writing style are saved in the agent's own memory.** Say "add Dana as a VIP", "show my VIP list", "remove Dana from my VIPs", "add pricing sheet as a topic" or "learn my writing style". You can see and edit what is saved in Glean under Settings, Memory. Each person has their own.
4. **Re-write, Ignore and Undo keep working in later messages.** Before, a Re-write could lose the board after a few minutes.
5. **A shorter chat reply.** The board opens next to the chat, and the reply is one line. If a reply draft could not be made, the reply says which and why, after one automatic retry.
6. **Better reading of long emails.** A request at the end of a long email, such as "please send me the headcount numbers by end of day", is no longer missed.
7. **Promises are counted more exactly.** "I will send the invoice by Friday and the contract by Monday" gives two promises. A promise that was kept in a separate conversation no longer shows as open.
8. **Names instead of email addresses** on cards for requests you sent.
9. **The brief email has one button, "Open this run in Glean".** The commitment rows show the same square number as the board.
10. **Draft clean-up:** a reply draft you delete in Outlook leaves its card. Your own earlier briefs never show as items.

### What you must do once

- **Add your VIPs and topics again, and learn your writing style again.** The old Excel sheet is not read any more, so everything saved there is gone from the board. Say "learn my writing style" once, and the agent learns it from your last sent emails.

### Good to know

- To update the board, run the agent again. The Refresh button on the canvas redraws the board in a different design.
- Reply drafts leave out any decision for you and show "[fill in]" instead. Check each draft before you send it. The agent never sends mail.
- The agent works best on Claude Sonnet 5.5. Another model gave worse results in testing.

### Not yet tested

- A scheduled 8 AM run after the publish, and a second user on the published agent. Check the first scheduled brief of the first user.
- Users who set the old Excel sheet up keep the file in their OneDrive. It is not deleted.
