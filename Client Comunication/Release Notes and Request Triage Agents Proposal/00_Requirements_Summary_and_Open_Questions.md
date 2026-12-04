# Requirements Summary and Open Questions

Source: project update call of November 24, 2026 (71 minutes), transcript in the folder above this one.

Prepared by: Evince Development. Status: draft for Micah Laughlin's approval.

Agent proposals in this folder:

1. [Release Notes and Feature Announcement Agent](Release_Notes_and_Feature_Announcement_Agent/Proposal.md)
2. [Request Intake and Triage Agent](Request_Intake_and_Triage_Agent/Proposal.md)

Diagrams with descriptions (Mermaid): [Release Notes diagrams](Release_Notes_and_Feature_Announcement_Agent/Diagrams.md), [Request Intake diagrams](Request_Intake_and_Triage_Agent/Diagrams.md)

Feasibility check on Glean, its agents and the tools: [Feasibility Check](Feasibility_Check.md)

User stories with acceptance criteria: [Release Notes stories](Release_Notes_and_Feature_Announcement_Agent/User_Stories.md), [Request Intake stories](Request_Intake_and_Triage_Agent/User_Stories.md)

Both follow the same layout as the Month-End Financial Workbook Processing Agent and the General-Ledger Upload and Reconciliation Agent proposals.

## What the client asked for

On the call, Micah Laughlin asked for two things in the Glean environment. The recording marks one action item for both: "Draft requirements for release-notes/traffic-cop Glean agent, send to Micah for approval". He also said it is not an emergency and should start once the current production features are caught up.

| # | Need | What he said it should do | Where in the recording |
| --- | --- | --- | --- |
| 1 | Release notes and announcements | Tell the Perimeter team what is new in production without people writing each message. Keep a repository of everything built so anyone can ask what was added or what an app can do. Plain, friendly language, credit for every update. Separate audiences for RTC and RTC eFax. Include Glean's monthly release notes. Tell requesters when their item is ready. | 6:00 to 9:13, 12:16 to 15:07, 1:00:02 to 1:02:39 |
| 2 | Request intake and triage | Read the shared glean@perimeterhealthcare.com mailbox, take a stab at what each message is, send it to the right party, and tell people when it is fixed. It does not need to be perfectly accurate. Misroutes are corrected on the regular call and the rules improved. | 9:21 to 12:16 |

How they connect: a request logged by the intake agent becomes a release entry when it ships. The release agent then credits the requester and tells them. For that reason the proposal keeps them as two agents that share one request log and one release repository.

## Decisions the client already made

1. Each release is announced one by one. There is no weekly digest. Volume is low.
2. Accuracy of the routing does not have to be 100 percent.
3. Announcements are plain, non-technical, and short. The team should get credit.
4. Scoping and prioritization stay with people.
5. Start after the current production features are caught up.
6. The Request Intake and Triage Agent starts on each new mail in the shared mailbox. There is no schedule.
7. The agent sends a proper acknowledgement email to the person who sent the message to glean@perimeterhealthcare.com.
8. The repository shows the newest release first. Each announcement email covers only the new release and does not repeat earlier ones.
9. The person who sends the release note is accountable for it.
10. The standard release email format is dropped for now. Evince will provide the format itself.
11. The check that Evince states a change is in production is removed. The person who sends the release note reviews the plain English draft and approves it before it is sent.
12. The repository stores properly formatted release notes. When a note is shared, in an announcement email or in a chat answer, the agent shares it as plain English notes.
13. The Request Intake and Triage Agent sends no weekly summary. Misroutes are still raised on the regular call and corrected by hand.

## Answered open questions

The numbers are kept so the user stories can still refer to them.

| Question | Answer |
| --- | --- |
| Q2. Announcements one by one, as a Friday digest, or both? | One by one only. |
| Q6. Can Glean start the agent on each new email, or does it check the mailbox on a schedule? | On each new mail, no schedule. This still has to be confirmed in the Glean builder. |
| Q8. May the agent send an automatic "we got it" reply? | Yes. It should be a proper acknowledgement message. |
| Q9. Load past releases at the start, and how far back? | The latest release should be on top. Emails do not need to mention past releases. |
| Q11. Is a standard Evince release email format OK? | Dropped for now. Evince will provide it later. |

## Still open

1. **Q1. Who is the data team?** In the recording the data team is called "Delico" and once "LECO", which looks like a transcription error. Which team and which address should data questions go to?
2. **Q3. When could sending become automatic?** Who approves is answered: the person who sends the release note is accountable. The pilot length and the point at which sending becomes automatic are not.
3. **Q4. Who is on the RTC and RTC eFax distribution lists, and which address does the email come from?** The recipient lists and the sender address still need to be named.
4. **Q5. Where should the request log and release repository live?** For example a SharePoint list, an Excel workbook, or somewhere else Glean can read.

## Assumptions in the drafts

These are parked as assumptions and are to be confirmed with Micah. Q7 and Q10 were asked as questions and are now parked here.

1. Routing targets are the four kinds of request named on the call: data questions, agent builds or tweaks, ideas to discuss with Micah, and Glean support issues.
2. A named human approves every announcement at first. We read Micah's answer as: the person who sends the release note is accountable and acts as that approver, reviewing the plain English draft.
3. Only people allowed to share release notes can start the release process. We read the answer to Q4 this way.
4. Neither agent reads patient or referral data. Amy Evans said on the call that patient data must not leave the tenant, and the drafts are built around that.
5. No effort or timeline estimate is included. The call gave none, and it should follow Micah's approval.
6. Release announcements follow this order: the agent converts the release note to plain English and puts it into the designed email template, the person who sent the release note reviews and approves the draft, and the agent sends it to the relevant audience.
7. Q7, Glean help desk: version one does not use a help desk connector. The agent reads the help desk update emails that reach glean@perimeterhealthcare.com. A connector can be added later if Micah wants it.
8. Q10, Glean MCP connector: the first version does not wait for it. It works from the release note that Evince sends, and the connector is added later once security allows.
9. Glean can start the intake agent on each new mail in the shared mailbox. This is a requirement from Micah and is still to be confirmed in the Glean builder.

## Other items from the call that are not part of these two agents

These have their own action items in the recording and are not covered here:

1. RTC changes: waitlist clean-up when a patient is admitted, bed-available marker and sort order, 50 MB upload limit with .doc and .txt files and zip rules, editable payer field with a link to the source page, checklist and status work, multiple bed holds, a configurable list for the status email.
2. Missing referral examples for the email ingestion issue, which Amy Evans is chasing.
3. Research into a HIPAA-compliant way to track where users click.
4. Fixes to the Outlook email agent: the Email plus Chat setting not saving, a link from the email to the chat, a more compact layout, and whether to batch the Ignore actions.
