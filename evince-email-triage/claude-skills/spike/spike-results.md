# Spike results: what the Microsoft 365 connector can do in Claude

Status: in progress. The view-only connector works. P1, P6, P7 and P8 are still to run in Claude. Milestone 0 of `evince-email-triage/docs/plan.md`. Do not start Milestone 1 until the user approves this table.

## Task 0.1: Prerequisites (fill in with the user)

| Item | Answer | Date |
|---|---|---|
| Claude plan (Team or Enterprise) | Enterprise| |
| Organization owner | Can't disclose| |
| Entra Global Administrator | Cna't disclose| |
| Pilot size | 3| |
| Test tenant and test mailboxes | 1| |
| Microsoft 365 connector enabled by the owner | Yes, connected | 2026-12-10 |
| Connected account | kishang@evincedev.com (Kishan Gajipara, Tech Lead). Confirm this is the intended test account | 2026-12-10 |
| Write tools set to Needs approval | Not needed. No write permission was granted at all (see scopes below) | 2026-12-10 |
| Entra consent granted | Yes, read permissions only | 2026-12-10 |
| Search test ("search my mail for test") returns results | Yes. Returned results with subject, sender, a short summary, a link and paging | 2026-12-10 |
| Granted permissions | Mail.Read, Mail.Read.Shared, Mail.ReadBasic, MailboxFolder.Read, MailboxItem.Read, Calendars.Read, Calendars.Read.Shared, Files.Read, Files.Read.All, Sites.Read.All, Chat and ChatMessage read, Channel read, OnlineMeetings, transcript, recording and AI insight read, User.Read, User.ReadBasic.All. No write, send or Files write permission. | 2026-12-10 |

## Task 0.2: Capability probes

Result is yes or no. Decision follows the design: ship without a function that fails, and ask the user before building the custom connector.

| Probe | What it tests | Result | What was seen | Decision |
|---|---|---|---|---|
| P1 | A skill can run a script (`print("ok")`) | | | |
| P2 | Set and remove the category "Brief: Ignored" on a test mail | No | No mail write permission granted, and the connector in this session has no tool to change a mail | Ignore and Undo wait for the write request |
| P3 | Read and write a test workbook in OneDrive (separately) | Read: likely yes. Write: no | Files.Read is granted, Files write is not. Reading a workbook not yet tried | VIPs, topics and style can be read but not saved until the write request |
| P4 | Update the body of a reply draft, line breaks and quoted original kept | No | No mail write permission | Drafts and Re-write wait for the write request |
| P5 | Send a test mail to the user's own address with an approval card showing the recipient | No | No send permission | The emailed brief waits for the write request |
| P6 | A page in chat with a button that sends a typed command back (artifact or inline) | | | |
| P7 | A value saved in one chat can be read in a new chat | | | |
| P8 | The desktop app can run the skill on a schedule | | | |

## What the connector returns (checked 2026-12-10, view-only account, instruction "go on")

Mail search (`outlook_email_search`)
- Returns per message: id, uri, subject, sender, a short summary, received and sent time, importance, isRead, hasAttachments, webLink.
- Does not return: conversationId, categories, flag, recipients (the fields are null), the preview text V2 uses.
- At most 25 per page, paging by offset up to 1000 or by cursor. Folder filter works (Inbox, Sent Items, Drafts and so on). Unread filter is not offered as a parameter.
- Rejected combinations: oldest with a text query, a date with a text query inside a folder.
- Sent Items search does return recipients (addresses and names), as one combined list. To and Cc cannot be told apart. Inbox results show recipients as empty, so who a received mail was addressed to is only known from a full read. Sent Items showed a total count (163 in the test mailbox), so paging can be counted exactly.
- Accepted calendar and meeting invites appear in Sent Items as mails with no summary. They are automatic replies in V2 terms and must be filtered.

- Correction from a second check: a search with the folder named (Inbox) does return recipients for received mail, the earlier null came from a search with no folder. So always search with folderName set to Inbox or Sent Items. A group-list mail (sent to a group address) returned no named recipients.
- Inbox total counts are returned too (271 in the test mailbox).
- Real-data smoke test (8 inbox, 8 sent, kept in the scratchpad, not in the repo): the adapter and the saved-pages runner fed the real triage script. Calendar accepts were dropped, two sent replies to the same people joined one conversation, newsletter senders were flagged automatic by the existing rule except one (a Zoom marketing address), and both folders were flagged unfinished because only a few results were read.
- Calendar events come back with times in UTC and a timeZone field. V2's script treats the time as local, so a calendar step must convert to the mailbox time zone, or show the zone. Still open for Task 1.3.

Storage check (2026-12-10, user asked to look for storage before choosing how to get mail to the scripts): reading a mail message with `?as=file` is ignored, the message comes back inline as JSON. The file option exists only for OneDrive and SharePoint files and mail attachments. The Files permission is read-only, so nothing can be written to OneDrive. The connector therefore offers no place where the scripts can reach mail. Decision (user, 2026-12-10): go with option a, copy only the fields the adapter reads and cap at the newest 100 messages per folder. The board says when it was capped, and the "mailbox not complete" check enforces it. Note: in Claude Code, large tool results are saved to disk automatically, but the pilot runs on the web and desktop app where that is not known, so the design does not rely on it.

Decision (2026-12-10, user): conversation grouping uses option a, the hybrid. Search the inbox and Sent Items, group by cleaned subject and people, and do a full read only for candidate threads, capped at 15 as in V2. Revisit with option c (read when grouping looks uncertain) if testing shows grouping errors.

Full message (`read_resource` on a mail uri)
- Returns: id, subject, bodyPreview, body (HTML), categories, conversationId, flag, importance, internetMessageId, isDraft, isRead, parentFolderId, receivedDateTime, sentDateTime, sender, toRecipients, ccRecipients, bccRecipients, attachments, webLink.
- Does not return inferenceClassification.
- Size warning: one reply thread came back at about 93,000 characters of body. Reading many full messages is slow and costly.

Calendar search (`outlook_calendar_search`)
- Returns per event: subject, organizer, attendees with names, start and end as dateTime plus timeZone (UTC in the cases seen), location, summary, importance, showAs, isAllDay, isCancelled, isOrganizer, my response, recurrence, categories, webLink.
- At most 25 per page, with a total count.

What this changes in the port
1. Conversation grouping: the search has no conversationId, and only a full read gives it. V2's reply matching depends on it. Decision needed: group by normalized subject and sender from the search, or read each message (slow, costly), or a mix.
2. Unread vs read: V2 queried unread and read mail separately. Here every search returns isRead, so one inbox search with a date filter replaces the two queries.
3. Paging: 25 per page instead of 50 or 100, so the "never build on an unpaged page" rule must count pages, not rows.
4. Body size: V2 read at most 15 full messages. Keep that cap and strip quoted history and images before reading, or the cost is too high.
5. Calendar times: V2 treated times as local. Here times come with a timeZone, so show them with the zone and convert only when the mailbox zone is known.
6. Categories and flags: only a full read shows them, so the Ignore filter (view only for now) cannot see categories on search results alone.

## Review

User review of this table: pending.
