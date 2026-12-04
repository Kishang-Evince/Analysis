# User Stories: Release Notes and Feature Announcement Agent

Source: project update call of November 24, 2026, and the proposal in this folder (Proposal.md).

Prepared by: Evince Development. Status: draft for Micah Laughlin's approval.

How to read this: each story has an ID, the story, and acceptance criteria. Stories marked "Evince addition" come from the proposals and not from the call. Stories that depend on an open question list it in the Needs column (OQ numbers refer to the open questions in the Requirements Summary). Priority and effort are not set. They follow Micah's approval.

Roles used:

1. **Perimeter team member**: anyone who sends a request or reads an announcement.
2. **Requester**: a team member who sent a request to the intake mailbox.
3. **Micah Laughlin**: requirement owner and approver.
4. **Triage owner**: the named person who handles unclear requests.
5. **Receiving party**: the data team, Evince, or Glean support, whoever gets a routed request.
6. **Evince delivery lead**: the person at Evince who confirms releases and maintains the rules.
7. **Approver**: the named person who approves announcements during the pilot.

## Capturing releases

| ID | Story | Acceptance criteria | Needs |
| --- | --- | --- | --- |
| RL-01 | As an Evince delivery lead, I want to give the agent a production release email or an approved call summary, so that it can start the announcement. | 1. The agent accepts a release email or an approved call summary.<br>2. It identifies the product, release date, and each separate change.<br>3. The agent announces a change only when Evince has stated it is deployed to production, with a release date. It does not check the production systems itself.<br>4. Items that are planned, in testing, or only discussed, or that have no clear production statement, are not announced and go to the exception list. | |
| RL-02 | As Micah, I want one repository entry per change, so that the history is complete and searchable. | 1. Each entry has product, audience, headline, plain description, requester, request date, release date, source, and status.<br>2. The same change is never entered twice.<br>3. The repository keeps version history. | OQ5 where the repository lives |
| RL-03 | As Micah, I want the repository to start complete, so that questions about earlier features have answers. | 1. Releases already in production can be loaded once.<br>2. Loaded entries show their source.<br>3. How far back to load is agreed before the load. | OQ9 backfill range |

## Writing announcements

| ID | Story | Acceptance criteria | Needs |
| --- | --- | --- | --- |
| RL-04 | As a Perimeter team member, I want short, friendly, non-technical updates, so that I understand what changed without reading technical detail. | 1. Each entry is written in plain language and stays short.<br>2. Technical terms and internal names the audience does not need are removed.<br>3. No patient, resident, or referral detail appears. If found in an input, it is removed and flagged to Evince. | |
| RL-05 | As an RTC user or an RTC eFax user, I want to receive only the updates for the application I use, so that the message is relevant to me. | 1. Each entry has an audience.<br>2. A separate announcement is prepared for each audience.<br>3. Distribution lists are kept in an admin location and can be changed without changing the agent. | OQ4 lists and sender address |
| RL-06 | As a requester, I want to be told when my request is live and to see my team credited, so that I know my request was acted on. | 1. A request is matched to a release entry using the shared request log.<br>2. The requester is notified only when a match exists.<br>3. The announcement credits the requesting team or person, including for small changes.<br>4. Who asked and when asked is stored and does not need to appear in the email. | Depends on RT-08 |
| RL-07 | As a Perimeter team member, I want Glean's monthly release notes included, so that I hear about new platform features. | 1. A section with relevant Glean updates is added to the monthly announcement.<br>2. The section shows the source. | |
| RL-15 | As a Perimeter team member, I want every announcement in the same clear, designed email layout, so that updates are easy to recognise and read. | 1. The agent puts the plain English text into one agreed email template.<br>2. The template has a header, a short section per change, a thank you line, and a where-to-ask footer.<br>3. The template is agreed with Micah before go-live. | Evince addition |

## Approval and sending

| ID | Story | Acceptance criteria | Needs |
| --- | --- | --- | --- |
| RL-08 | As an approver, I want to check and approve each release note before anything is written or sent, so that only correct, production-ready changes are announced. | 1. Every release note waits for approval during the pilot.<br>2. The approver can approve, edit, or return it to Evince.<br>3. Conversion to plain English and sending start only after approval.<br>4. The approval is recorded with the approver name and time. | OQ3 who approves |
| RL-09 | As Micah, I want to choose between sending each update as it is confirmed and a Friday digest, so that people are not flooded. | 1. Sending mode is a setting, per product if needed.<br>2. In digest mode all approved entries for the week go in one message.<br>3. Switching a product to automatic sending needs Micah's decision. | OQ2 one by one, digest, or both |
| RL-10 | As an Evince delivery lead, I want to be told when an announcement cannot be sent, so that no update is silently lost. | 1. A failed send creates a notice to Evince.<br>2. Unmatched, unsent, and unclear items appear on an exception list. | Evince addition |
| RL-11 | As an approver, I want corrections to a sent announcement drafted by the agent and approved before sending, so that errors are fixed safely. | 1. The agent drafts the correction and references the original.<br>2. The correction follows the same approval step. | |

## Answering questions

| ID | Story | Acceptance criteria | Needs |
| --- | --- | --- | --- |
| RL-12 | As a Perimeter team member, I want to ask in Glean chat what was added in a month, what an application can do, or what changed most recently, so that I do not need to search emails. | 1. Answers come only from the repository.<br>2. Each answer shows dates and sources.<br>3. If the answer is not recorded, the agent says so and does not guess. | |
| RL-13 | As Micah, I want a catalogue of what each application does today, so that "what can RTC do" always has an answer. | 1. There is one catalogue entry per application, updated from each release.<br>2. It covers RTC, RTC eFax, the Outlook email agent, and later agents. | Evince addition |
| RL-14 | As Micah, I want the time from request to release for each item, so that I can see how quickly requests are met. | 1. The lead time is calculated from the request date and release date.<br>2. It can be viewed by product and by period. | Evince addition |

## Stories shared with the Request Intake and Triage Agent

These stories appear in the folder of both agents.

| ID | Story | Acceptance criteria | Needs |
| --- | --- | --- | --- |
| SH-01 | As Micah, I want the two agents to use one request log and one release repository, so that a request becomes a release entry without retyping. | 1. The intake agent writes to the request log.<br>2. The release agent reads the request log and the intake agent reads the release repository.<br>3. A request keeps one request number from receipt to release. | OQ5 |
| SH-02 | As Perimeter security, I want neither agent to read patient or referral data, so that patient data stays in the tenant. | 1. Neither agent is connected to referral, patient, or resident sources.<br>2. Connector and mailbox permissions are reviewed periodically. | |
| SH-03 | As Micah, I want both agents to start after the current production features are caught up, so that existing work is not delayed. | 1. Build starts only after Micah approves the requirements.<br>2. The start date follows catch-up of the current production features. | |
