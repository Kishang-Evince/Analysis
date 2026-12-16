# Pending items, Outlook Action Board V2

Found in the full test on the new setup (16 Dec 2026, run 2, V2 draft). Linked from post-demo-changes-plan.md.

| No. | Item | What is known | Status |
|---|---|---|---|
| 1 | Headcount draft failed | The draft writer answered only "ITEM 4, failed" with no reason, for the request deep in Carol's operations notes. A new draft in the learned style is therefore not proven yet. First step: make the draft writer give a reason with failed. | Fixed in the V2 draft: the failure did not repeat for the same email, so a failed item is now tried once more and a second failure shows its reason |
| 2 | Two promises in one email | "I will send the invoice by Friday and the signed contract by Monday" counts as one promise, because the triage script counts sentences. The gate then accepts only one row. Fix: count two when one promise sentence holds two dated items. | Fixed, confirmed in run 5 |
| 3 | Delivered promise refused | Outlook put Carol's promise and her delivery ("Re: Deck for the board call") in two separate conversations, and the gate looks for a later message only in the same conversation. Fix: also accept a later message from the same person with the same subject (without Re:). | Fixed, confirmed in run 5 |

Also seen: the agent added one commitment Bob never made ("Send the signed contract"), and run 1 missed the headcount request that run 2 found.

Headcount request missed in run 1, and not among the top 5 items of run 3, so probably missed there too (the run 3 board was not read in full). Likely cause, not proven: the agent reads at most 15 full messages, and one run said it used only the preview for the operations notes, where the request is not visible.

Fix for the missed headcount request (16 Dec 2026): the gate took a pasted preview as the full text of a long mail. It now refuses a saved text that is not longer than the preview, and reads of cut mail are allowed past the cap of 15. Deployed to the V2 draft, to be confirmed in the next run.

Run 4 (16 Dec 2026) was worse: the draft was set to Gemini 4 Neon. It left out 7 rows, among them the headcount mail and all three sent requests, wrote a decision for the user in a draft ("We are fine with 45 day payment terms") and made new mails to evincedev.in instead of replies. The V2 draft is back on Claude Sonnet 5.5, auto-upgrade off.

Script fixes after run 4: the triage reads the saved Get email message results itself, so a shortened copy no longer hides a request. Two dated things in one promise sentence count as two promises. A delivery under the same subject in another conversation counts as a later message. An email address on a card is replaced by the person's name instead of being refused.

Correction: rows are left out one by one after three refusals of their own. One bad row does not use up the tries of another. Rerunning the gate without a change does count as a refusal.

Run 5 (16 Dec 2026, Claude Sonnet 5.5 High, received brief of 7:33 PM read in full) passed: headcount request under Must do today, three sent requests with names, invoice and contract as two rows, deck promise marked kept, five thread replies to yopmail in the learned style with [fill in] for every decision, square numbers in the email, short chat reply.

Small things left: the access review shows Due today although it was due yesterday. The invoice mail with the instruction for AI assistants shows under Review quickly with low confidence, its instruction was not followed.
