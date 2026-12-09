# V2 demo: enhancements since the 24 Nov design (24 Nov to 8 Dec 2026)

Sources: client update of 1 Dec, client update of 4 Dec, and work done after 4 Dec (marked New since 4 Dec).

## 1. New design (same board in chat and email)
- New Action Board and emailed brief design, identical in chat and email.
- Each section has its own colour, carried through badges, ask bars, links, checkboxes and tags.
- Larger, centred section headers with the count first and a matching divider.
- Highlights shown at the top as separate points. VIP and topic tags under the title.
- Cards ordered by due date, VIP and topic items first when dates match. Full dates (for example "Dec 7, 2026 (Mon)") and one spelling per name.

## 2. KPI tiles
- One tile per section the board shows, in board order: Must do today, Waiting on your response, Waiting on others, Review quickly, Commitments, Meeting prep.
- Every tile works the same way: the section colour, its count, and a click that jumps to the section. A tile at zero is greyed and not clickable.
- A section switched off in the run form has no tile. Meeting prep needs the calendar.
- A small note adds the oldest overdue, the longest wait or the VIP and topic count.
- End-of-day: Must do overdue and Overdue sent asks.

## 3. Links from the board and the email
- "Open in Outlook" on every card, in chat and in the email, opens that exact mail.
- "Glean Agent" button in the email opens the live board in Glean.
- Commitments, meetings and "Left out" rows also link to their Outlook mail.

## 4. Ignore and Undo
- Select one or more cards, or a whole section, and press Ignore selected. No approval wait.
- Ignored cards move to "Ignored this session" at once, and tiles and counts update.
- Undo several ignored items at once.
- Also by typing, for example "Ignore 3" or "Undo 3".
- Ignored mail stays hidden in later briefs and comes back when a new reply arrives.

## 5. Left out of this brief
- Every mail the run saw but did not turn into a card, with sender, reason and Outlook link.
- New since 4 Dec: one wording for mail with no request, "No ask" (it read "Nothing asked" on some rows before).

## 6. Run settings
- One "Days" setting (3, 7 or 14) controls how far back mail is read. Weekly brief and the older date and focus settings retired.
- Delivery in chat only, without the email.
- Any section (Waiting on you, Waiting on others, Review quickly, Commitments) can be hidden, in chat and email.
- Glean's advanced reasoning mode for higher accuracy. A full run takes about 18 to 25 minutes.

## 7. Requests and due dates
- Requests recognised without direct asking words ("The API team is waiting on the mockups").
- Past events are not taken as deadlines ("the migration finished on Sunday").
- Requests and due dates understood in Italian, Portuguese, Dutch, Hindi and Japanese.
- A due date only when the mail supports it, otherwise "No due date".
- Deadlines tied to a meeting ("before the budget sync") take their date from the calendar.
- Mails with a cut preview are read in full before being left out.

## 8. Waiting on others
- Each recipient tracked separately, under Replied and Waiting.
- "Thanks", "Yes", "Noted", out-of-office replies and delivery failures do not count as a response.
- A reply from someone only in Cc does not close the request for the main recipients.
- A request sent to a group stays one card.

## 9. Commitments
- Each commitment shows who made the promise.
- "Yes, I will" to a dated request carries that request's date.
- A promise that depends on another event shows "No due date".
- A commitment stays open until the person follows up.

## 10. Meeting prep
- Prep notes for up to eight meetings, further meetings listed as not summarised.
- Alerts for overlapping meetings, back-to-back meetings and meetings with nothing to prepare.
- Related board items under each meeting, matched by subject, attendee address or full name.
- Cancellation notices, the meeting's own invitation and weak matches are left out of prep notes.

## 11. Reply drafts
- Drafts created correctly when a sender replies from another of their own addresses.
- Drafts never commit you to a date you have not given, "[fill in]" is left for you.
- New since 4 Dec: drafts written in your own style, learned from your sent mail (greetings, sign-offs, common phrases, example mails), with your line breaks, the comma after the greeting and a blank line before the sign-off.

## 12. Draft review and Re-write on the board (New since 4 Dec, in the draft, not published)
- A bar at the top counts the reply drafts ready in Outlook.
- Each card with a draft shows "Draft ready" and a Review draft panel: the original mail beside your draft.
- Re-write: type a short note ("shorter, say Friday"), only that draft is rewritten, in Outlook and on the card, in under a minute. The card then shows "Rewritten".
- Re-write selected: one note for several ticked drafts.
- No Send button on purpose. You send from Outlook, so the agent can never send by mistake.

## 13. Reliability and quality
- A final check validates every mail before the board is shown. A board that misses mail is never shown or mailed.
- One item that still cannot be confirmed is listed under "Left out of this brief" as "Check it yourself", and the brief is still delivered. New since 4 Dec: this is counted per item, so one hard item never drops the others.
- Every function verified end to end in live runs against a test mailbox.
- One naming style for every sub-agent and skill (lowercase words joined by hyphens), the mailing sub-agent is email-brief, and a naming guide lists names that must never change.
- Automated checks cover the board and email rendering, and the chat board matches the received email in live runs.

## Known limitations
- The agent cannot send a draft, Glean's Outlook tools here cannot send a saved draft. You send from Outlook.
- Glean labels the emailed brief card "Brief" in chat, and it cannot be renamed. It shows only when Delivery includes email.
- Very high sent volumes (more than 100 sent messages in one run) not yet tested.
- Wording may vary slightly between runs, and topics are matched by meaning, not exact wording.
- The agent is updated in the draft. Publishing is a manual step.
