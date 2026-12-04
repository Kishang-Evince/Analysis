# Requirements Summary and Open Questions

Source: project update call of November 24, 2026 (71 minutes), transcript in the folder above this one.

Prepared by: Evince Development. Status: draft for Micah Laughlin's approval.

Agent proposals in this folder:

1. [Release Notes and Feature Announcement Agent](Release_Notes_and_Feature_Announcement_Agent/Proposal.md)
2. [Request Intake and Triage Agent](Request_Intake_and_Triage_Agent/Proposal.md)

Diagrams with descriptions (Mermaid): [Release Notes diagrams](Release_Notes_and_Feature_Announcement_Agent/Diagrams.md), [Request Intake diagrams](Request_Intake_and_Triage_Agent/Diagrams.md)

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

1. Weekly or per-release updates are both acceptable. Volume is low.
2. Accuracy of the routing does not have to be 100 percent.
3. Announcements are plain, non-technical, and short. The team should get credit.
4. Scoping and prioritization stay with people.
5. Start after the current production features are caught up.

## Open questions for Micah

1. In the recording the data team is called "Delico" and once "LECO", which looks like a transcription error. Which team and which address should data questions go to?
2. Should announcements go out one by one, as a Friday digest, or both?
3. Who approves announcements during the pilot, and when could they move to automatic sending?
4. Who is on the RTC and the RTC eFax distribution lists, and which address should the email come from?
5. Where should the release repository and the request log live: a SharePoint list, an Excel workbook, or somewhere else Glean can read?
6. Does Glean allow a new-message trigger on the shared mailbox, or do we poll it on a schedule? To be confirmed in the Glean builder.
7. Can the Glean help desk and its ticket updates be read through a connector?
8. May the agent send an automatic acknowledgement to the requester?
9. Should we load past releases into the repository when we start, and how far back?
10. Micah mentioned linking Evince's Claude-based RTC notes to the Glean agent through the Glean MCP connector once security allows. Should the first version wait for that?
11. The release agent cannot check production itself, so it relies on Evince stating in the release email that a change is deployed to production. Is Micah happy for Evince to use a standard release email format with fixed fields (product, change, deployed to production yes or no, production date, requester when known)?

## Assumptions in the drafts

1. Routing targets are the four kinds of request named on the call: data questions, agent builds or tweaks, ideas to discuss with Micah, and Glean support issues.
2. A named human approves every announcement at first.
3. Neither agent reads patient or referral data. Amy Evans said on the call that patient data must not leave the tenant, and the drafts are built around that.
4. No effort or timeline estimate is included. The call gave none, and it should follow Micah's approval.
5. Release announcements follow this order: a named person checks and approves the release note, the agent verifies it against the Evince statement that it is deployed to production, the agent converts it to plain English, puts it into a properly designed email template, and sends it to the relevant audience. This is our assumption and is to be confirmed with Micah.

## Other items from the call that are not part of these two agents

These have their own action items in the recording and are not covered here:

1. RTC changes: waitlist clean-up when a patient is admitted, bed-available marker and sort order, 50 MB upload limit with .doc and .txt files and zip rules, editable payer field with a link to the source page, checklist and status work, multiple bed holds, a configurable list for the status email.
2. Missing referral examples for the email ingestion issue, which Amy Evans is chasing.
3. Research into a HIPAA-compliant way to track where users click.
4. Fixes to the Outlook email agent: the Email plus Chat setting not saving, a link from the email to the chat, a more compact layout, and whether to batch the Ignore actions.
