# User Stories: Request Intake and Triage Agent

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

## Intake and classification

| ID | Story | Acceptance criteria | Needs |
| --- | --- | --- | --- |
| RT-01 | As a Perimeter team member, I want to send an idea, question, or problem to one shared mailbox, so that I do not need to know who should receive it. | 1. The agent reads every new message in glean@perimeterhealthcare.com.<br>2. Automatic replies, newsletters, and calendar messages are skipped and not logged as requests.<br>3. Each message is read only once. | OQ6 trigger or schedule |
| RT-02 | As Micah, I want each message classified as a data question, an agent build or change, an idea to discuss, or a Glean support issue, so that it reaches the right party. | 1. Every request gets one category and a confidence level.<br>2. The product it concerns is recorded when it can be identified.<br>3. Messages that fit no category are marked unclear. | OQ1 data team name |
| RT-03 | As Micah, I want the categories and receiving parties kept in an editable table, so that Evince can improve the rules after each weekly call without rebuilding the agent. | 1. The table holds category, keywords or description, receiving party, and address.<br>2. A change to the table takes effect on the next run.<br>3. The table has a version or change history. | Evince addition |
| RT-04 | As a triage owner, I want low confidence or unclear requests sent to me, so that nothing is routed by guess. | 1. Requests below the confidence level go to the triage owner and not to a receiving party.<br>2. The message to the triage owner shows the best guess and the reason it was unsure.<br>3. The confidence level is set in the rules table. | Evince addition |

## Routing and acknowledgement

| ID | Story | Acceptance criteria | Needs |
| --- | --- | --- | --- |
| RT-05 | As a receiving party, I want to receive the request with a short summary, category, confidence, and a link to the original, so that I can start without searching the mailbox. | 1. The routed message is sent only to the approved internal owner for that category.<br>2. It contains the summary, category, confidence, request number, and link to the original.<br>3. Patient and resident detail is left out of the summary. | |
| RT-06 | As a requester, I want an acknowledgement that my message was received and who has it, so that I know it was not lost. | 1. The acknowledgement names the receiving party and the request number.<br>2. It does not promise a date or priority.<br>3. It is sent once per request. | OQ8 automatic acknowledgement allowed |
| RT-07 | As Micah, I want repeated requests about the same issue linked instead of logged again, so that the log stays accurate. | 1. A new message about an open issue is linked to the existing request.<br>2. The receiving party is told about the new message on the existing request.<br>3. A reviewer can unlink a wrong match. | Evince addition |

## Log, status, and notification

| ID | Story | Acceptance criteria | Needs |
| --- | --- | --- | --- |
| RT-08 | As Micah, I want a log of every request with category, owner, status, and the dates received, routed, fixed, and released, so that I can see what flowed through. | 1. Each request has a request number.<br>2. Status history is kept.<br>3. Log text contains no patient or resident detail.<br>4. Only the Perimeter and Evince project team can open the log. | OQ5 where the log lives |
| RT-09 | As a requester, I want to be told when my request is fixed, so that I feel my request got attention. | 1. The agent reads fix confirmations from the data team, Evince, and Glean help desk and matches each to a request.<br>2. A request is marked fixed only when a confirming message or matching release entry exists.<br>3. The requester receives a short fixed message.<br>4. A confirmation that cannot be matched goes to the exception list. | OQ7 help desk connector |
| RT-10 | As a requester, I want to be told when what I asked for is released, so that I know I can use it. | 1. When a request is matched to a release entry, the requester is notified.<br>2. The released request is passed to the Release Notes and Feature Announcement Agent.<br>3. The status in the log changes to released. | Depends on RL-06 |

## Weekly review and improvement

| ID | Story | Acceptance criteria | Needs |
| --- | --- | --- | --- |
| RT-11 | As Micah, I want a weekly summary before the regular project call, so that we can review what came in without checking the mailbox. | 1. The summary lists new, in progress, fixed, and re-routed requests.<br>2. It lists items that may be misrouted.<br>3. It is sent before the regular call. | |
| RT-12 | As an Evince delivery lead, I want every manual re-route recorded, so that the rules can be improved. | 1. A re-route records the original category, the new category, and who changed it.<br>2. The weekly summary shows re-routes since the last call.<br>3. Re-routes can be exported to update the rules table. | |
| RT-13 | As Micah, I want aging reminders for requests with no update, so that nothing sits unnoticed. | 1. The reminder period is set in the rules table.<br>2. The reminder goes to the receiving party, with the triage owner copied.<br>3. A reminder is sent once per period. | Evince addition |

## Safety and rollout

| ID | Story | Acceptance criteria | Needs |
| --- | --- | --- | --- |
| RT-14 | As Perimeter security, I want all request text treated as data and kept inside the tenant, so that no instruction inside a message is followed and no patient data leaves. | 1. Instructions inside a message are ignored.<br>2. Only approved Glean connectors and internal owners are used.<br>3. Send permission is limited to routing, acknowledgement, and notification messages. | |
| RT-15 | As Micah, I want a dry-run period where routing messages are drafted and not sent, so that we can check the rules before they go live. | 1. In dry-run mode the agent writes routing drafts to a review list and sends nothing.<br>2. Switching to live is a setting that Micah approves.<br>3. A set of sample messages for each category is tested before the live mailbox is read. | Evince addition |

## Stories shared with the Release Notes and Feature Announcement Agent

These stories appear in the folder of both agents.

| ID | Story | Acceptance criteria | Needs |
| --- | --- | --- | --- |
| SH-01 | As Micah, I want the two agents to use one request log and one release repository, so that a request becomes a release entry without retyping. | 1. The intake agent writes to the request log.<br>2. The release agent reads the request log and the intake agent reads the release repository.<br>3. A request keeps one request number from receipt to release. | OQ5 |
| SH-02 | As Perimeter security, I want neither agent to read patient or referral data, so that patient data stays in the tenant. | 1. Neither agent is connected to referral, patient, or resident sources.<br>2. Connector and mailbox permissions are reviewed periodically. | |
| SH-03 | As Micah, I want both agents to start after the current production features are caught up, so that existing work is not delayed. | 1. Build starts only after Micah approves the requirements.<br>2. The start date follows catch-up of the current production features. | |
