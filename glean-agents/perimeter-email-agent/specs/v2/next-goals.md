# Next goals (from the 24 Nov 2026 client call, after 1:00)

Nothing here is built. Each item needs a discussion first, then a decision, then implementation.

## 1. Email density and field choice (discuss first)

Client feedback: the email looks good and reads easily, but each item takes too much space. Not every field in a card is equally important.

To decide together before any change:
- Which fields stay visible on every card (the ask, who, due, days are the likely core).
- Which fields move behind a fold or into chat only (Confidence, Ownership, Messages, Updates, Action).
- Whether chat and email keep the same field set. They match today and the client asked for that.
- A short draft of the lean card to compare against the current one.

## 2. Card label audit (identify the confusing labels)

Client feedback: the "Reply" label was not understood. "Reply" is the value of the Action field, one of Reply, Review, Approve, Send, Decide, Complete or Attend, and it defaults to Reply when unclear.

Labels and values to review with the client, with the reason each can confuse:

| Where | Label or value | Possible confusion |
|---|---|---|
| Card grid | Action: Reply, Review, Approve, Send, Decide, Complete, Attend | Reads like a button or a status, not "what you need to do". It defaults to Reply when unclear. |
| Card grid | Confidence: High, Medium, Low | Unclear whose confidence it is (the agent's reading of the email). |
| Card grid | Ownership: Owned, Direct and similar | Internal word. Not obvious to a reader. |
| Card grid | Messages: a number | A count with no context (messages in the thread). |
| Card line | Why, Due | Why: the reason the card was included. Due: can say "No due date (urgent)" or "(tied to: ...)". |
| Card rows | Original, Latest, More, Also | Short names. "More" and "Also" do not say what they hold (more asks, also waiting on). |
| Waiting cards | Sent, Staleness, Days waiting, Follow-up, Responses | Staleness is internal wording. Follow-up holds advice such as "Follow up today". |
| Day badge | "7 days", "Not overdue" | Not clear whether it counts days waiting or days overdue. |
| Tiles | Must do today, VIP and topic items, Waiting on others, Oldest overdue | Oldest overdue shows days only for the Must do items. |
| Tags | VIP, Topic: x | Clear for people who set the lists, less so for others. |
| Left out list | No ask, Acknowledged, Automated, Hidden by setting | Reason codes shown as words. |

Proposed step: agree plain replacement wording for each row with the client, then change them in one pass. Renaming a label means changing the script, its tests and the data guide together.

## 3. Chat link in the email (blocked outside our control)

The exact chat and canvas link of a run cannot be read by the agent. Glean confirmed this, and the only built option is the agent page. A feature request to Glean is the route (the Feedback and Ideas board).

## Known documentation drift

The data guide still lists the old morning tile set ("Open items, Must do today, Waiting on others, Oldest overdue"). The current set is Must do today, VIP and topic items, Waiting on others, Oldest overdue.
