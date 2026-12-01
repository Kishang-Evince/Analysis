# Which section a card goes in

## 0. Does it get a card at all?
A conversation (one card per conversationId) is dropped before sectioning if any of these hold:
- **Replied:** you sent a reply after the newest inbound message that answers or delivers the ask (Step 2/7). An acknowledgement, a promise or a partial answer does not count, so it stays as Pending.
- **Automatic or no-reply:** out-of-office, delivery failure, read receipt, calendar response, bulk or newsletter sender.
- **Class D (ignore):** no real ask, low-signal or broad FYI mail.
- **Ignored:** marked `Brief: Ignored` or removed by the ignore-actions skill (counted in "Ignored items hidden").
- **Duplicate ask:** another conversation holds the same ask.
- **End-of-day or a SHOW_ setting of no:** left out on purpose.

Every mail without a card needs a reason code in classified.json: ACK, INFO, DUP, REPLIED or LATER. The completeness gate checks these. Rows left out this way are what feeds "Left out of this brief".

## 1. Inbound classes (Step 5)
| Class | Rule |
|---|---|
| **A, Must act** | The ask is assigned to you, with explicit or implied urgency. A due date or urgency label is shown. |
| **B, Should respond** | A response from you is likely, with no hard deadline. |
| **C, Review quickly** | A possible or indirect ask, or a Low-confidence ask. A brief scan, no immediate action. |
| **D, Ignore** | See section 0. |

A and B need a clear direct ask, or a High or Medium indirect ask. They are marked Owned with Confidence High or Medium.

**Edge rules (Step 6):**
- You are only in Cc, but the body clearly asks you to act: Owned, Confidence Medium.
- Sent to a team alias, or you are mentioned but not assigned: Class C, unless the text names you or clearly assigns the work.
- Sender writes "just checking", "following up" or "any update on": that is an indirect ask. Take the earlier ask and its due date as the Original ask. If the earlier ask was to you, it becomes Class A.
- A new message arrived after your reply: still actionable, do not drop it.
- A card whose primary ask has Low confidence goes to Class C, whatever its date.

## 2. The four sections
| # | Section | Goes here when |
|---|---|---|
| 1 | Must Do Today | Class A **and** overdue or due today. |
| 2 | Waiting on Your Response | Class A not overdue and not due today, **plus** all Class B. |
| 3 | Waiting on Others | You sent it and it still awaits a response (see 3). It never goes into 1, 2 or 4. |
| 4 | Review Quickly | Class C. |
| 5 | Commitments | Promises you made ("Mine") and promises others made to you ("Others owe me"). Fields: who, what, due, status. |
| 6 | Meeting prep | One entry per non-cancelled meeting today, plus a line for each unsummarized meeting. |

Due-date wording ("tomorrow", "EOD", "Friday") is resolved against the email's sent date, not today. An item due today is **not** overdue.

## 3. Waiting on Others: a sent mail qualifies if
Include if any of these:
- Request language: "can you", "please review", "let me know", "any update".
- Approval or confirmation seeking: "okay to send", "does this look right".
- A direct question expecting a decision.
- Subject has Action Required, Request, Approval or Review.
- It is flagged or high importance.

Exclude if any of these:
- Pure FYI, thank-you or acknowledgement.
- Automated forward, calendar message or no-reply recipient.
- A closing reply ("thanks", "got it").
- Every To recipient has already replied substantively.

If an inbound card and an outbound request cover the same conversation, only the inbound card is shown, with "Also waiting on: names."

**Staleness** (whole days since sent): Recent 0 to 1, Aging 2 to 3, Overdue 4 or more.

## 4. Order inside a section
1. Overdue or due today
2. Due soon or time-sensitive
3. No deadline but clearly waiting on you
4. Review quickly

Ties: explicit urgency, then a sender follow-up on an unanswered ask, then sender importance (manager, leadership), then newest message. VIP and topic matches sort first within their bucket and never change the section. Waiting on Others sorts Overdue, Aging, Recent, then by importance and flag.

## 5. Morning vs end-of-day
- **Morning:** all sections.
- **End-of-day:** only Must Do items due **before** today, and Waiting on Others items that are **Overdue**. No sections 2, 4, 5 or 6. If nothing qualifies: "All clear for the rest of today."

## 6. KPI tiles (computed by the script from the sections)
- Morning: Open items = cards in all sections; Must do today = section 1; Waiting on others = section 3; Oldest overdue = largest days overdue in section 1.
- End-of-day: Must do overdue, Overdue sent asks, Oldest overdue, Longest wait.