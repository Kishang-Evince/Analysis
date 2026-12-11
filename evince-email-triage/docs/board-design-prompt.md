# Prompt: design variants of the Daily brief board

Paste everything between the two lines into Claude. Then attach the reference image and paste the board JSON where marked.

---

You are a senior product designer and front-end developer. Design the Daily brief, a read-only board that shows one executive what needs them today, built from their Outlook mail and calendar.

## What I give you

1. A reference image. Take its feel from it: shape language, colour logic, type character, density, and how it uses one strong accent. Do not copy its content or its exact layout.
2. A JSON object with the day's data (below). It is the only source of content.

## What you make

Make 3 variants of the board. Each variant is one self-contained HTML file with inline CSS and a little inline JavaScript if needed. No external fonts, libraries, images or network requests. Use a system font stack.

The variants must differ in layout and structure, not only in colour. For example, one can lead with a row of big figures and stack cards below, another can use a two-column layout with a sticky summary, another can group everything on a single timeline of due dates. Choose three different ideas yourself, name each in one short line, and do not reuse the same arrangement.

You are free to change the layout, the order of fields inside a card, and how sections are arranged on the page. You are not free to drop, merge or hide data.

## The rule that matters most: no data lost

Every value in the JSON must appear on the page, readable without any click, except the fields marked "folded" below, which may sit behind a Details control as long as the control is visible and keyboard reachable. Before you finish, walk the JSON field by field and confirm each one is on the page. If a value is empty or missing, show nothing for it, never a placeholder like "N/A".

### Sections and their meaning

Keep these six sections, in this order of priority. You may place them side by side or in tabs only if all six stay visible or one tap away and each shows its count.

| JSON key | Section title | Meaning |
|---|---|---|
| must | Must do today | The reader owes an action and it is urgent |
| waitingYou | Waiting on your response | Someone asked the reader something |
| waiting | Waiting on others | The reader asked someone and is waiting |
| review | Review quickly | Low confidence items to glance at |
| commitments | Commitments | Two lists: mine, and others owe me |
| meetings | Meeting prep | Upcoming meetings with related mail |

Show the count of each section next to its title. Write the section titles exactly as in the table.

### Summary

At the top, show one summary item per section with its count, as links that jump to that section. Show the title "Daily brief" and the date from asOf. Show vipLine if present. The summary tile for "Must do today" must stand out when its count is above zero.

### Card fields

For cards in must, waitingYou and review:

| Field | Show as | Notes |
|---|---|---|
| person | Card title | Add a small VIP mark when vip is true |
| subject | Under the title | |
| topic | A small tag | Only when present |
| ask | The main line of the card, the largest text | Label it "What you need to do" |
| why | Labelled "Why it's here" | |
| due | Labelled "Due" | Also drives the due state, see below |
| confidence | Labelled "How sure we are" | High, Medium or Low. Show as words, and you may add a visual scale |
| action, ownership, messages, original, latest, more | Folded Details | Label each field. "messages" is a count |
| link | A button "Open in Outlook" that opens in a new tab | Hide the button when link is missing |
| cid | Do not show | Internal id |

For cards in waiting:

| Field | Show as |
|---|---|
| recipients | Card title |
| subject | Under the title |
| daysWaiting | A chip such as "Waiting 5 days" |
| asked | The main line, labelled "You asked" |
| followUp | Labelled "Follow-up" |
| responses | Labelled "Responses" |
| sent, staleness | Folded Details |
| link | "Open in Outlook" button |

Cards are numbered 1, 2, 3 and so on in reading order across sections, and the number stays visible on the card.

### Due state

Work out a state for each card from due and asOf. Overdue means the date is before asOf or the text says passed. Today means it equals asOf. Otherwise none. Show the state as a chip and let it change the card's look, so overdue and today read first. Never use colour alone, the chip must carry words such as "2 days overdue", "Due today" or "No due date". Overdue and today must look different from each other.

### Commitments

Two groups with the group names "Mine" and "Others owe me". Each row shows who, what, due and status. If overdue is true on a row, mark it overdue in words.

### Meeting prep

Each entry in meetings.entries is a text block of lines. Show the first line as the meeting title and time, and the remaining lines as related notes. Make any URL a link. If meetings.unsummarized has items, list them under a small heading "Not summarized".

### Footer

Show summary (the text) at the bottom as the left-out note. Show it in full.

### Fixed notice

Show this sentence once near the top, in quiet type: "View only. Ignore, Undo and draft Re-write need write access and are not available yet." Do not draw any button for ignore, undo, select or re-write.

## Design brief

- Mode: a tool the reader scans in under a minute. Scan first, then act. The reader must see overdue and due today items, the count per section, and who is waiting on them within seconds.
- Use the reference image for mood and accent logic. Use one strong accent for "needs you now", one neutral action colour for buttons, and a separate semantic colour for overdue. Do not use more than one accent.
- Pick a type scale and keep to it. Numbers use tabular figures. Headings use balanced wrapping.
- Light and dark: define the light palette as the base tokens, then redefine the tokens for dark under prefers-color-scheme and also under data-theme="dark" and "light". Check contrast of body text at 4.5 to 1 or better, in both themes.
- Phone: works at 390 px width with no sideways scroll, side gutters of at least 16 px, tap targets at least 40 px high.
- Keyboard: every link and control has a visible focus ring. Details controls open with the keyboard.
- Motion: none that is needed to read. Respect prefers-reduced-motion.
- Everything is readable on first paint. No content waits for a scroll or a click, except the folded Details.
- Do not use emoji as icons. If you need icons, draw small inline SVG in one stroke weight.
- Avoid these defaults: warm cream with a serif and terracotta, near-black with a neon accent, purple to blue gradient, identical rounded cards everywhere, everything centred.
- Copy: use the words in the JSON and the labels given above. Do not invent facts, names or numbers. Do not use em dashes or semicolons in any text you write.

## Output format

For each variant give, in this order:

1. A one-line name and one sentence on its layout idea.
2. The complete HTML file in its own code block, with a `:root` block at the top of the style tag holding 4 to 6 named colour tokens, font tokens, and a one-line comment on the layout idea.
3. A short data check: a list of every JSON field and where it appears, with any field you folded under Details.

Then stop. Do not add advice or extra variants.

## The data

```json
{
    "asOf": "Dec 11, 2026",
    "chatId": "f9080a7ed70046b0acda265b89280f46",
    "vipLine": "VIP: dana | VIP: bob | TOPIC: pricing sheet | TOPIC: Expense",
    "must": [
        {
            "person": "Dana Whitfield (VP)",
            "subject": "Pricing sheet for the board call ",
            "ask": "Send the updated pricing sheet",
            "action": "Send",
            "confidence": "High",
            "ownership": "Owned",
            "messages": 1,
            "why": "Direct send request with a passed deadline from a VIP sender.",
            "due": "Dec 8, 2026 (Tue), passed",
            "original": "Dec 8, 2026 (Tue), Dana Whitfield (VP)",
            "latest": "Dec 8, 2026 (Tue), Dana Whitfield (VP)",
            "link": "https://example.com/dummy-link",
            "cid": "DUMMY_CID_12345",
            "vip": true,
            "topic": "pricing sheet"
        },
        {
            "person": "Bob Singh",
            "subject": "Supplier contract sign-off ",
            "ask": "Confirm the 45-day payment terms",
            "action": "Reply",
            "confidence": "High",
            "ownership": "Owned",
            "messages": 1,
            "why": "Direct confirmation request with a passed EOD deadline from Bob.",
            "due": "Dec 8, 2026 (Tue), passed",
            "original": "Dec 8, 2026 (Tue), Bob Singh",
            "latest": "Dec 8, 2026 (Tue), Bob Singh",
            "link": "https://example.com/dummy-link",
            "cid": "DUMMY_CID_12345",
            "vip": true
        },
        {
            "person": "Alice Morgan",
            "subject": "Q3 sheet review ",
            "ask": "Review the Q3 sheet",
            "action": "Review",
            "confidence": "High",
            "ownership": "Owned",
            "messages": 1,
            "why": "Direct review request with a passed Thursday deadline.",
            "due": "Dec 10, 2026 (Thu), passed",
            "original": "Dec 8, 2026 (Tue), Alice Morgan",
            "latest": "Dec 8, 2026 (Tue), Alice Morgan",
            "link": "https://example.com/dummy-link",
            "cid": "DUMMY_CID_12345"
        }
    ],
    "waitingYou": [],
    "waiting": [
        {
            "recipients": "Dana Whitfield (VP)",
            "subject": "Budget approval ",
            "asked": "Approve the Q1 budget by Dec 11, 2026 (Fri).",
            "sent": "Dec 8, 2026 (Tue)",
            "staleness": "Aging",
            "daysWaiting": 3,
            "followUp": "Follow up today",
            "responses": "Replied: none. Waiting: Dana Whitfield (VP).",
            "link": "https://example.com/dummy-link",
            "cid": "DUMMY_CID_12345",
            "vip": true
        },
        {
            "recipients": "Bob Singh, Carol Reyes (Manager)",
            "subject": "Vendor list ",
            "asked": "Send both vendor lists by Dec 10, 2026 (Thu).",
            "sent": "Dec 8, 2026 (Tue)",
            "staleness": "Aging",
            "daysWaiting": 3,
            "followUp": "Follow up today",
            "responses": "Replied: none. Waiting: Bob Singh, Carol Reyes (Manager).",
            "link": "https://example.com/dummy-link",
            "cid": "DUMMY_CID_12345",
            "vip": true
        },
        {
            "recipients": "Vendor Sales",
            "subject": "Licence quote ",
            "asked": "Share the quote for 20 licences.",
            "sent": "Dec 8, 2026 (Tue)",
            "staleness": "Aging",
            "daysWaiting": 3,
            "followUp": "Follow up this week",
            "responses": "Replied: none. Waiting: Vendor Sales.",
            "link": "https://example.com/dummy-link",
            "cid": "DUMMY_CID_12345"
        }
    ],
    "review": [],
    "commitments": {
        "mine": [
            {
                "who": "Dana Whitfield",
                "what": "Send the revised forecast to Dana",
                "due": "Dec 11, 2026 (Fri)",
                "status": "Open",
                "link": "https://example.com/dummy-link",
                "cid": "DUMMY_CID_12345"
            }
        ],
        "others": [
            {
                "who": "Bob Singh",
                "what": "Share the signed NDA with Kishan",
                "due": "No due date (tied to: once legal signs it)",
                "status": "Waiting",
                "link": "https://example.com/dummy-link",
                "cid": "DUMMY_CID_12345"
            }
        ]
    },
    "meetings": {
        "entries": [],
        "unsummarized": []
    },
    "summary": "Inbound: 18 emails excluded (4 already replied to, 14 noise). Outbound: 7 sent emails excluded (informational, no ask).",
    "gate": "ok",
    "excluded": [
        {
            "subject": "Re: Four questions about a scheduled agent we are rolling out to many users",
            "from": "help@gpt.com",
            "code": "NOASK",
            "reason": "support follow-up offers help, no user action requested",
            "link": "https://example.com/dummy-link"
        },
        {
            "subject": "Glean release notes for the week of 7th December 2026",
            "from": "noreply@gpt.com",
            "code": "AUTO",
            "reason": "Automated mail",
            "link": "https://example.com/dummy-link"
        },
        {
            "subject": "Welcome to the Glean Community",
            "from": "noreply.community@gpt.com",
            "code": "AUTO",
            "reason": "Automated mail",
            "link": "https://example.com/dummy-link"
        },
        {
            "subject": "Sign in to Glean Community",
            "from": "noreply.community@gpt.com",
            "code": "AUTO",
            "reason": "Automated mail",
            "link": "https://example.com/dummy-link"
        },
        {
            "subject": "Your one-time passcode for Glean",
            "from": "help@gpt.com",
            "code": "NOASK",
            "reason": "automated passcode notice, no response requested",
            "link": "https://example.com/dummy-link"
        },
        {
            "subject": "Request for access to Glean  received",
            "from": "mssecurity-noreply@microsoft.com",
            "code": "AUTO",
            "reason": "Automated mail",
            "link": "https://example.com/dummy-link"
        },
        {
            "subject": "Automatic reply: Out of office ",
            "from": "alice.morgan@evincedev.in",
            "code": "AUTO",
            "reason": "Automated mail",
            "link": "https://example.com/dummy-link"
        },
        {
            "subject": "Quote options ",
            "from": "vendor.sales@evincedev.in",
            "code": "IGNORED",
            "reason": "Ignored earlier",
            "link": "https://example.com/dummy-link"
        },
        {
            "subject": "Thanks for the approval ",
            "from": "carol.reyes@evincedev.in",
            "code": "ACK",
            "reason": "approval already acknowledged by Carol",
            "link": "https://example.com/dummy-link"
        },
        {
            "subject": "Weekly partner insights ",
            "from": "no-reply-closedtitle@evincedev.in",
            "code": "AUTO",
            "reason": "Automated mail",
            "link": "https://example.com/dummy-link"
        },
        {
            "subject": "Signed NDA ",
            "from": "bob.singh@evincedev.in",
            "code": "INFO",
            "reason": "promise only, tracked under Commitments",
            "link": "https://example.com/dummy-link"
        },
        {
            "subject": "Four questions about a scheduled agent we are rolling out to many users",
            "from": "help@gpt.com",
            "code": "REPLIED",
            "reason": "support answered all four questions",
            "link": "https://example.com/dummy-link"
        },
        {
            "subject": "Vendor call ",
            "from": "vendor.sales.test@yopmail.com",
            "code": "INFO",
            "reason": "meeting invitation only, no response requested",
            "link": "https://example.com/dummy-link"
        },
        {
            "subject": "Budget sync ",
            "from": "dana.whitfield.test@yopmail.com",
            "code": "NOASK",
            "reason": "calendar invitation, not a reply request",
            "link": "https://example.com/dummy-link"
        },
        {
            "subject": "Bug list ",
            "from": "alice.morgan.test@yopmail.com",
            "code": "COMMIT",
            "reason": "Tracked under Commitments",
            "link": "https://example.com/dummy-link"
        },
        {
            "subject": "Revised forecast ",
            "from": "dana.whitfield.test@yopmail.com",
            "code": "COMMIT",
            "reason": "Tracked under Commitments",
            "link": "https://example.com/dummy-link"
        },
        {
            "subject": "Canceled: Orion check-in",
            "from": "alice.morgan.test@yopmail.com",
            "code": "INFO",
            "reason": "canceled calendar invitation, no response expected",
            "link": "https://example.com/dummy-link"
        },
        {
            "subject": "Canceled: Pluto check-in",
            "from": "alice.chen.test@yopmail.com",
            "code": "INFO",
            "reason": "canceled calendar invitation, no response expected",
            "link": "https://example.com/dummy-link"
        }
    ],
    "hidden": 4
}
```

---

## Notes for the person using this prompt

- Get the JSON from a run folder's `board.json`. The sample used in the design work is in the session scratchpad as `sample.json`. Remove the `gate` and `hidden` keys if you want a shorter paste. The prompt already tells the model to ignore `cid`.
- Attach the reference image to the same message.
- To get a new set, change only the reference image. To steer the layout, add one line under "What you make", for example "At least one variant must use a two-column layout".
- If the output drops a field, reply with the field name and ask the model to rerun the data check. The data check list is how you catch it.
- A variant that passes the data check can become the live board only when its structure matches the page generator's structure. A free layout needs a matching change to the page generator, or the board has to be produced from this prompt directly instead of from the generator.
