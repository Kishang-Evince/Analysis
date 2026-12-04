# Feasibility Check: Traffic Cop and Release Notes Agents on Glean

Prepared by: Evince Development. Status: desk check, draft for review.

This is a desk check plus a look at your Glean tenant on December 4, 2026. It compares each feature in the two proposals with what Glean documents, with what we already proved in the Perimeter Outlook Action Board agent, and with what the agent builder in your tenant offers. We only looked. No trigger was run, nothing was published, and nothing was sent.

## How to read the evidence

| Label | Meaning |
| --- | --- |
| Assistant | Answered by the Glean Assistant in your tenant on December 4, 2026, citing Glean docs. It can make mistakes, so treat it as a pointer and not a promise |
| Tenant | Seen in the agent builder of your Glean tenant on December 4, 2026 |
| Docs | Stated in the Glean documentation. The copy we hold was fetched on October 13, 2026, so newer releases may differ |
| Tested | We saw it work in our own Perimeter Outlook Action Board agent in Preview, October and November 2026 |
| Unverified | Not stated in the docs and not tested. Needs a Glean support answer or a quick test |

| Verdict | Meaning |
| --- | --- |
| Feasible | Supported and low risk |
| Workaround | Supported only in a different shape than the proposal describes |
| Confirm | Depends on an answer from Glean, Perimeter IT or an admin |
| Not supported | Glean does not offer it |

## Summary

1. Both agents are buildable on Glean. Nothing in either proposal is blocked outright.
2. The biggest risk is the shared mailbox `glean@perimeterhealthcare.com`. The Glean docs and the Glean Assistant agree that the standard Outlook trigger and tools work on the mailbox of the signed-in user, and shared or delegated mailbox use is not established. A dedicated licensed user mailbox is not documented as a supported workaround. The Assistant pointed to a beta Microsoft Outlook App service credential that can scope Exchange access to named mailboxes. That is the first thing to confirm with Glean support.
3. "Start on each new mail" is supported. Your tenant offers an Outlook content trigger with the events New email received, New email, and New email in real time. It runs as the user who activated it.
4. The sender review step in the Release Notes agent cannot rely on the "Wait for user input" tool in a background run. The simplest supported shape is an interactive run in Glean chat, where the sender approves the send on Glean's confirmation card. An email-reply approval is also possible but needs a second trigger and stored state.
5. The request log and the release repository can live in a SharePoint list or an Excel workbook. The docs say the SharePoint tools only read lists, but your tenant's SharePoint pack also has Create, Update and Delete list item tools. The pack still needs a one-time Connect.
6. The Glean MCP idea is weaker than assumed. Glean agents that send email, or that wait for a person, cannot be exposed as MCP tools.

## Traffic Cop agent

| # | Feature | How we would build it | Evidence | Verdict | Notes |
| --- | --- | --- | --- | --- | --- |
| T1 | Start on each new mail, no schedule | Content trigger, source Outlook, event "New email" or "New email in real time". Filters: Category, Cc, Folder, From, To, Sender domain, Recipient, Importance, Subject | Tenant, Docs | Feasible | The event text says a new email or reply is sent or received in any mailbox. A To or Recipient filter can pick out mail for glean@. There is also a Run trigger test button. At least one filter is advised, and there is an hourly run quota. Runs as the activating user |
| T2 | Read the shared mailbox glean@perimeterhealthcare.com | Standard Outlook pack on a dedicated user mailbox, or the beta Microsoft Outlook App service credential scoped to the mailbox | Docs, Tenant, Assistant | Confirm | Not established for shared or delegated mailboxes. A dedicated licensed user mailbox is not documented as supported. The service credential is beta, does not change the per-user trigger model, and says Outlook writes need user approval. Confirm with Glean and Perimeter IT |
| T3 | Classify a message with a confidence level | The agent model, guided by instructions and a skill | Tested | Feasible | Output varies between runs. In our board agent the card count varied from 11 to 22 for the same input. The client accepts imperfect routing, so this is acceptable |
| T4 | Routing rules table that Evince edits without rebuilding | Excel workbook read with Get range | Tested | Feasible | Reading and writing a workbook on the signed-in user's OneDrive worked. A sheet name must be given or the read fails |
| T5 | Request log with request number, status and dates | SharePoint list (Create and Update list item, Tenant) or an Excel workbook (Update range and Insert range, Tested) | Tenant, Tested | Feasible with care | Two mails arriving together could race on the same rows. Keep the log append-only |
| T6 | Send the routed message to the owner | Outlook Email pack Send email, Reply to email or Forward message, or the Email Automation pack "Send email from Glean" | Tenant, Tested, Assistant | Feasible with admin setup | A background run can send without a click only if an admin allows the write tool to run without confirmation and the builder sets that step to run without confirmation. Otherwise the run can fail at the approval step |
| T7 | Acknowledgement email to the sender | Outlook Email pack Reply to email or Send email, or Email Automation "Send email from Glean" (SendGrid, meant for notification emails) | Tenant, Assistant | Feasible with admin setup | Same admin setting as T6. Replying to a sender is a dynamic destination, which Glean advises against for background runs. Limit it to the Perimeter domain and skip automatic replies |
| T8 | Read fix confirmations and update the request status | Same new-mail trigger, match on the request number | Docs | Feasible | Put the request number in the routed message subject so a reply can be matched |
| T9 | Read Glean help desk tickets | Unknown. The Zendesk connector indexes Zendesk tickets. The Zendesk tool only adds comments | Docs, Assistant | Confirm | Glean does not publish which system its own support uses. The Assistant could not confirm Zendesk. Fallback: read the update emails if they reach the agent mailbox. This is already an assumption |
| T10 | Link repeated requests about the same issue | The agent compares a new message with the request log | Unverified | Feasible, best effort | Matching is approximate |
| T11 | Send unclear requests to a named triage owner | Email to the triage owner from the rules table | Docs | Feasible | The "Wait for user input" tool cannot be used in a background run, so use email |
| T12 | Treat mail text as untrusted | Sender filter, fixed recipient allowlist, no instruction following | Docs | Feasible with care | Glean advises caution with the email inbox as a background input because it can carry hostile content |
| T13 | Do not read patient data | Do not attach any referral or patient source | Docs | Feasible | A message body may still contain patient detail. The log text must be kept short |

## Release Notes agent

| # | Feature | How we would build it | Evidence | Verdict | Notes |
| --- | --- | --- | --- | --- | --- |
| R1 | Start when Evince sends a release note | Content trigger on Outlook "New email" filtered on From or Subject, or an interactive run | Docs | Feasible | The release note must reach the mailbox of the user who activated the trigger |
| R2 | Split into one entry per change, skip duplicates, match to the request | The agent model, plus the request log read from Excel | Tested | Feasible | Duplicate checks are approximate |
| R3 | Store each change as a properly formatted release note, newest first | SharePoint list (Create and Update list item) or an Excel workbook (Insert range at the top) | Tenant, Tested | Feasible | The SharePoint pack needs a one-time Connect. A list sorts newest first by date column |
| R4 | Convert to plain English | The agent model | Tested | Feasible | Wording quality needs a review step, which the proposal already has |
| R5 | Designed email template | A script skill that builds the HTML, then Outlook Send email | Tested | Feasible | We mailed a designed HTML brief from our own agent. Check the finished layout in the Outlook web app and the desktop app |
| R6 | Sender reviews and approves the draft before it is sent | Interactive run in Glean chat, where the sender approves on the write confirmation card. Or an email reply approval, since the New email trigger also fires on replies | Docs, Tenant | Workaround | "Wait for user input" cannot be scheduled and cannot be used through MCP or API. An email reply approval needs a second trigger and a stored pending row |
| R7 | Send to RTC and RTC eFax distribution lists | Outlook Email pack Send email, or Email Automation "Send email from Glean", to fixed list addresses | Tenant, Docs | Confirm | The list addresses and the sender address are still open question Q4 |
| R8 | Answer questions from the repository in Glean chat | A chat agent over a SharePoint list that the SharePoint connector indexes, or a workbook read with Get range | Assistant, Tested | Feasible with limits | The Assistant says SharePoint list items are searchable after crawling and Glean Chat can use them. Not every list type is crawled, and draft content is excluded. Likely still a separate chat agent from the mail-triggered one |
| R9 | Include Glean's monthly release notes | Web search or fetch of the public release notes, or paste in by hand | Docs | Feasible | Glean advises care with open web search in background runs |
| R10 | Tell the requester their item is live | Outlook Email pack Send email, or Email Automation "Send email from Glean", to the requester address from the request log | Docs, Assistant | Feasible with admin setup | Same admin setting as T6 |
| R11 | Exception list | A sheet in the workbook | Tested | Feasible | |
| R12 | Evince's Claude feeds the repository through the Glean MCP connector | Glean MCP server | Docs | Not supported for this agent | Agents with write tools, or with a human approval step, cannot be added as MCP tools. Claude can still use the built-in search, chat and read tools |

## Tools we would use

| Need | Glean tool or setting | Status |
| --- | --- | --- |
| Build style | Auto mode agent with skills, as in our current agents. Workflow mode only where a fixed order is needed | Used before |
| Start on a new mail | Content trigger, Outlook, New email | Docs |
| Read and send mail | Microsoft Outlook Email pack (7 read tools, 13 write tools): List messages, Get email message, Get outlook profile, Reply to email, Send email, Forward message, Create email draft, Create a draft reply, Move message to folder, Update email message, plus Create email rule and Delete message that we would not use | Tenant, Used before |
| Notification email that does not use a mailbox | Email Automation pack, one tool: Send email from Glean (uses SendGrid) | Tenant |
| Request log, rules table, release repository | Microsoft SharePoint pack (9 read tools, 10 write tools, including Create, Update and Delete list item, Create folder and Upload file to folder). Or Microsoft Excel extension tools: List files, Get session, List worksheets, Get range, Update range, Insert range, Add worksheet, Close session. Microsoft 365 pack: Create Excel sheet | Used before |
| Share the workbook with the team | OneDrive or SharePoint share tools | Docs |
| Designed HTML email | A script skill run in the Shell step | Used before |
| Split work into helpers | Sub-agents, as in our current agent | Used before |
| Notify by chat instead of mail | Microsoft Teams tools | Optional |
| Not needed | Zendesk tool, which only adds comments. Delete message, Create email rule and the SharePoint role tools, which are risky and not required | |
| Also offered in the tenant | Brave web search, Google Gemini, Microsoft Teams, Microsoft Outlook Calendar, Snowflake | |

**Seen in your tenant:** Trigger choices are Manually run, On a schedule, and Based on content updates. Content trigger sources are Outlook, Artifacts, OneDrive, Outlook Calendar and SharePoint. The Gmail, Slack, Jira and Salesforce sources from the docs are not shown. The new test agent offers Chat message and a Trigger input of type Outlook thread. The SharePoint pack showed a Connect button, so it is not yet authorised for the signed-in user.

**Admin and setup items:** Microsoft 365 connector and OAuth consent, the Outlook and Excel tool packs enabled, a dedicated agent mailbox, and an admin decision to let Send email and Reply to Email run without confirmation for the background agent.

## Limits that shape the design

1. The agent instructions are limited to 32,000 characters. Skills and sub-agent text do not count against it.
2. Every run has a cap on tool calls and on the size of each tool result.
3. A scheduled run stops after about 30 minutes. A slow Preview run in our own agent took 745 seconds, so keep each mail run small.
4. Background write tools need admin approval to run without confirmation.
5. Passing long Outlook message ids between agents corrupts them. Pass sender, subject and date instead.
6. A run costs credits. One of our full Preview runs used 2.18 credits.

## Answers from the Glean Assistant

We put five of the questions to the Glean Assistant in your tenant on December 4, 2026. It cited Glean documentation. Its answers are summarised here and are not a promise from Glean.

| # | Question | Answer | Status |
| --- | --- | --- | --- |
| 1 | Does the Outlook trigger or tool pack work on a shared or delegated mailbox? | The pack is user-authenticated and sends from the signed-in user's account. The New email trigger runs for each activating user, only on mail that user can access. Shared mailbox use is not established. A dedicated licensed mailbox is not documented as the supported workaround. A beta Microsoft Outlook App service credential gives agents an application identity with Exchange access scoped to named mailboxes | Not settled. Ask Glean |
| 2 | Can Send email and Reply to email run without an approval click in a background run? | Yes, if an admin allows the write tool to run without confirmation and the builder sets the step to run without confirmation. Otherwise the run can notify the user or fail at the approval step. The service credential page says Outlook writes need user approval | Answered, with an admin step |
| 3 | What is the hourly run quota for content triggers? | The public docs mention an hourly quota but give no number and do not say what happens when it is exceeded | Not answered. Ask Glean |
| 4 | Which system does the Glean help desk use? | Glean does not publish it. A Zendesk connector exists, but the docs do not say Glean's own tickets are in Zendesk. Update emails could be searchable if they sit in a mailbox in the Outlook connector scope | Not answered. Ask Perimeter or Glean |
| 5 | Is a SharePoint list indexed for Glean search? | Yes, with limits. Supported list types are crawled and become searchable. Draft content is excluded by default | Answered |

## Questions still to send to Glean support

1. **Shared mailbox.** Can the Microsoft Outlook App service credential (beta) be used with the Outlook New email content trigger and the Outlook Email tools to read and reply from `glean@perimeterhealthcare.com`? If not, what is the supported way to run an agent on a shared mailbox?
2. **Service credential approvals.** The service credential page says Outlook writes need user approval. Is there a supported way for a triggered run to send acknowledgement emails without a click when it uses a service credential?
3. **Trigger identity.** Can an independent agent with its own identity use the Outlook New email trigger, or is that Slack only?
4. **Approval step.** Is there any supported way for a background or triggered run to wait for a person's reply, other than a second trigger?
5. **One agent, two entry points.** Can one agent have both a content trigger and a chat entry point, or do we build a mail agent and a separate chat agent?
6. **Quota.** What is the hourly run quota for content triggers, and what happens when it is exceeded?
7. **Help desk.** Which system does the Glean help desk use, and can its tickets or update emails be read through a connector?
8. **Send email from Glean.** Can it send from a Perimeter address, and is it meant for customer-facing mail?
9. **MCP.** Is there a supported way to let Evince's Claude send a release note to a Glean agent that sends mail, given the MCP restrictions on write tools?
10. **Version.** Our copy of the docs is from October 13, 2026. Have any of the above changed since?

## What we could not verify

1. Whether the Outlook New email trigger can fire for a shared mailbox, and whether a To or Recipient filter for glean@ matches mail that arrives through forwarding.
2. Whether Send email from Glean (SendGrid) can send from a Perimeter address, and whether the mail would be delivered and not marked as spam.
3. The content trigger quota and the help desk system.
4. Real run cost and speed for a mail-triggered run. Our figures come from the Action Board agent.
5. Latency of the content trigger on a real mailbox.
6. The Assistant's answers were not checked line by line against the linked pages.
