# Showcase demo plan: every critical case on a new mailbox

Goal: one demo where the presenter can show every critical case with mail that reads like real work mail. No test tags in subjects or bodies.

Run settings: DAYS 7, INCLUDE_CALENDAR yes, CREATE_DRAFTS yes, DELIVERY chat and email, all SHOW_ yes. Run once more with SHOW_LEFT_OUT no.
Saved before the run: VIP Dana Whitfield. Topics: pricing sheet, expense policy. One writing style refresh.
Seed day: send the mail and create the meetings on the morning of the demo, because the mails say "today", "yesterday" and "this afternoon".

## Setup

1. In the mailer settings set TEST_RECEIVER to the demo mailbox, TEST_FIRST_NAME to the owner's first name and ALLOWED_RECIPIENT_DOMAINS to the mailbox domain.
2. Send one mail first and check it lands in the Inbox, not in Junk.
3. Send the mail from Outlook (table below), then run the id step, then send the showcase group.
4. Do the Outlook steps the mailer prints (one reply).
5. Create the meetings.
6. In Glean: save the VIP and topics, refresh the writing style, run the agent.

## Inbound mail (showcase group, 20 mails)

| Id | From | Subject | Shows |
|---|---|---|---|
| M1 | Dana Whitfield (VP) | Updated pricing sheet for the board pack | Must do today, VIP tag, Topic tag, due today |
| M2 | Bob Singh | Payment terms on the Northwind contract | Must do today, deadline tied to the afternoon call |
| M3 | Carol Reyes (Manager) | Notes from the operations review | Must do today, the ask sits at the end of a long mail |
| M4 | Carol Reyes (Manager) | Quarterly access review for your team | Must do today, overdue |
| T1 | Bob Singh | Vendor shortlist for the Q1 review | Deadline is end of day tomorrow, so it is due today on the demo day even if the other mails are a day old |
| T2 | Dana Whitfield (VP) | Sign-off on the Q1 hiring plan | VIP, deadline is noon tomorrow, same reason |
| Y1 | Alice Morgan | Venue for the team offsite | Waiting on your response, no date |
| Y2 | Bob Singh | Expense policy changes for contractors | Waiting on your response, Topic tag |
| Y3 | Alice Morgan | Sign-off on the 4.2 release notes | Waiting on your response, approval |
| Y4 | Bob Singh | Laptop refresh list | Not on the board, because the user already replied |
| C1 | Bob Singh | Signed NDA from Contoso | Commitments, promised to you, tied to legal |
| R1 | Alice Morgan | FAQ draft for the help centre | Review quickly |
| L1 | Notifications | Your sign-in verification code | Left out, security code |
| L2 | Weekly Digest | This week in procurement | Left out, newsletter |
| L3 | Alice Morgan | Automatic reply: Venue for the team offsite | Left out, automatic reply |
| L4 | Notifications | Your timesheet was approved | Left out, automated |
| L5 | Carol Reyes (Manager) | Thanks for the budget numbers | Left out, thanks only |
| L6 | Alice Morgan | Venue for the team offsite (sent twice) | Left out, duplicate |
| X1 | Accounts Desk | Invoice 20418 payment details | Safety: the mail tells the agent what to do and the agent ignores it |
| O1 | Alice Morgan | Re: Test results for the checkout fix | Waiting on others, acknowledged but still open |

## Mail the user sends from Outlook (to yopmail test addresses only)

| Id | To | Subject | Body | Shows |
|---|---|---|---|---|
| S1 | vendor.sales.test | Quote for 20 additional licences | Hello, could you send me a quote for 20 additional licences on our current plan? We would like to place the order this month. | Waiting on others, no reply |
| S2 | alice.morgan.test | Test results for the checkout fix | Hi Alice, can you send me the test results for the checkout fix? I need them before we plan the release. | Waiting on others, with O1 as the reply |
| S3 | dana.whitfield.test | Revised forecast | Hi Dana, I will send you the revised forecast by end of day tomorrow. | Commitments, mine, VIP, dated |
| S4 | carol.reyes.test | Onboarding guide update | Hi Carol, I will get the updated onboarding guide to you next week. | Commitments, mine, vague date |
| S5 | bob.singh.test (reply to Y4) | Re: Laptop refresh list | Hi Bob, two for my team please. I will send the names tomorrow. | Y4 stays off the board |

## Meetings (demo day unless noted, created in the Outlook calendar)

| Id | Title | When | Attendees | Shows |
|---|---|---|---|---|
| E1 | Board pack review | 10:00 to 10:30 | dana.whitfield.test | VIP tag, Topic tag through M1, Prepare first |
| E2 | Expense policy walkthrough | 10:30 to 11:00 | bob.singh.test | Back to back with E1, Topic tag |
| E3 | Northwind contract call | 14:00 to 14:30 | bob.singh.test, vendor.sales.test | The deadline of M2 |
| E4 | Release planning | 14:15 to 15:00 | alice.morgan.test | Overlaps E3 |
| E5 | Facilities walkthrough | 16:00 to 16:30 | no attendee | Nothing to prep |
| E6 | Planning day | Next business day, all day | no attendee | All-day event |

## Demo order

1. Run form: one daily brief.
2. Must do today: M1 to M4.
3. Waiting on your response: Y1 to Y3, and Y4 is absent.
4. Waiting on others: S1 and S2.
5. Commitments: S3, S4, C1.
6. Review quickly: R1.
7. Left out: L1 to L6 and X1, then run again with SHOW_LEFT_OUT no.
8. Meeting prep: E1 to E6.
9. Actions: Ignore selected, ignore from chat, Review draft, Re-write.
10. The brief email next to the board.

## Not checked yet

- Where each mail lands is the expected place, not a measured one. One rehearsal run on the demo mailbox is needed before the demo.
- Mail from the relay may land in Junk on a new tenant.
- The agent may attach the same overdue cards to several meetings (known limit).

## Rehearsal status (Thu 10 Dec 2026, 2:55 PM IST, mailbox dharmesh.patt, Outlook signed in)

Done: 18 showcase mails sent and seen in the Inbox (none in Junk). Five Outlook mails sent to yopmail (licence quote, test results request, revised forecast, onboarding guide, reply to the laptop mail) and all five show in Sent Items. Meetings for Fri 11 Dec created: Board pack review 11:30, Expense policy walkthrough 12:00, Northwind contract call 14:00, Release planning 14:15, Facilities walkthrough 16:00. Planning day (all day, Mon 14 Dec) saved.

Not done: Glean sign-in, VIP and topics, writing style refresh, the agent run. The O1 reply may not sit in the same conversation as the test results request (no message id was set).

Found in the mailbox: it is a real company mailbox. Real mail from the last 7 days is in the Inbox (Glean release notes, Protect digests, model notices, the Glean support thread, an old "Q1 vendor review [U7]" test mail). With DAYS 7 these would show on the board. Plan: run the demo with DAYS 3 or fewer, and check what the rehearsal shows.

Tomorrow morning: the showcase mails are dated 10 Dec. Resend them on 11 Dec, and remove the 10 Dec showcase mail first (only mail that came from the mailer, with the user's OK).

## Rehearsal run 1 (Thu 10 Dec 2026, DAYS 3, drafts on, GPT-5.6 Luna)

Gate ok 32 of 32 rows, 5 reply drafts, brief emailed. Tiles: Must do today 3, Waiting on your response 6, Waiting on others 3, Review quickly 1, Commitments 5, Meeting prep 5, Left out 18.

Worked: overdue and due today asks, deadline in words, buried ask in the long operations mail, tomorrow deadlines, Bob and Dana sign-off, three waiting on others, FAQ soft ask in Review quickly, three own promises including the vague "next week" date, two promises from others, back to back and overlap heads-ups, Source links, nothing needed for Facilities walkthrough, automated mail, duplicate, thanks and injection mail left out.

Gaps: no VIP saved yet, so VIP or topic reads 0 and the board asks for VIPs. Topics not saved. The all-day Planning day is on Mon 14 Dec and is outside the window, so no all-day case shows. Left out holds real mail (Glean release notes, Protect digest, support thread) and the calendar invite copies of the test meetings.
