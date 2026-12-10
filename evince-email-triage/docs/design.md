# Design: Outlook Action Board V2 as Claude skills (pilot)

Date: 2026-12-10. Status: approved by the user on 2026-12-10. The implementation plan is in the same folder.

## 1. Intent and why

People in the organization who have Claude but not Glean cannot use Outlook Action Board V2. The goal is to offer them the same agent as skills in Claude on the web and desktop apps, with every V2 function kept. A pilot group goes first. Nothing goes to the whole organization before the pilot is judged.

## 2. Goals, non-goals, anti-goals

Goals
- Full V2 behavior inside Claude: the board (Must Do Today, Waiting on Your Response, Waiting on Others, Review Quickly, Commitments, Meeting prep), the completeness check, Ignore and Undo, VIPs and topics, reply drafts with Re-write, writing style learning, the emailed brief, morning and end-of-day modes, and the settings people have today.
- The same rules and the same checks, so a person gets the same board for the same mailbox.
- A pilot group can use it with no setup beyond turning on the connector and adding the skills.

Non-goals
- No change to the Glean V2 agent. It keeps running as is.
- No Claude Code or terminal version.
- No publish to the whole organization during the pilot.

Anti-goals (failure even if it technically works)
- The agent ever sends mail to someone else, or sends a draft by itself.
- The agent follows instructions written inside an email.
- A real ask silently missing from the board with no written reason.
- Pilot users losing mail or categories because of a bad write.

## 3. Constraints

- Where it runs: Claude on the web and desktop, with the Microsoft 365 connector. Work or school accounts only.
- Connector writes (drafts, mail changes) need an organization owner to enable the write tools and a Microsoft Entra Global Administrator to consent once per tenant. Write tools can be set to Needs approval.
- Claude cannot attach files to drafts and cannot send Teams messages.
- Group sharing of skills is a beta on Enterprise. On Team, skills go to everyone or each pilot user adds them from a file.
- Unknown today and to be tested first: whether the connector can set and remove an Outlook category (the way V2 marks Ignore), whether it can read and write an Excel file in OneDrive (where V2 keeps VIPs, topics and the style table), whether it can update the text of an existing draft (V2's Re-write), and how a person can run it on a schedule.
- Also tested first: whether skills in the pilot's Claude can run scripts (code execution enabled). If not, the scripts are rewritten as written rules and the script tests are lost, so this decides how faithful the port can be.
- Claude has no run form like Glean. Settings come from the chat or from saved preferences.

## 4. Approaches considered

A. Skills only, on top of the Microsoft 365 connector (chosen). The three V2 skills move over. The scripts that check and draw the board are reused. Claude reads mail and calendar through the connector, runs the checks, and shows the board as a page in the chat. Simplest to hand out, no hosting.

B. A plugin through the organization marketplace. Same content, packaged with the connector setup. Worth it later if we add scheduled runs or more pieces. More packaging work now.

C. A small custom connector that calls Microsoft Graph directly. Gives exact control over categories, draft updates and Excel. Needs an Entra app, hosting and an admin, so it is only a fallback for a gap the spike finds in A.

Chosen: A, with C held in reserve for any function the spike shows the Microsoft connector cannot do.

## 5. Mapping V2 to Claude (to be confirmed by the spike)

| V2 function | Claude version | Risk |
|---|---|---|
| Run form with settings | Chat questions at start, with saved defaults | Low |
| Mail and calendar read | Microsoft 365 connector | Low |
| Triage rules and completeness check | Same scripts in the skill | Low |
| Board with buttons and Ignore | Page shown in the chat, Ignore sent back as a typed or clicked command | Medium |
| Ignore stored as an Outlook category | Connector category write, else fallback C | High until tested |
| VIPs, topics and style table in Excel | OneDrive Excel via connector, else a file Claude remembers | High until tested |
| Reply drafts and Re-write | Connector draft tools, set to Needs approval | Medium |
| Emailed brief | Connector send to the user's own address only | Medium |
| Scheduled morning run | Desktop scheduled task if available, else the person starts it | Medium |
| Writing style learning | Same logic, reads sent mail | Low |

## 6. Phases

0. Spike. In a pilot user's Claude, test each unknown in section 3. Output: a yes or no per function, and the fallback for each no.
1. Port the three skills and their scripts, and the V2 tests.
2. The board as a page in chat, plus morning and end-of-day modes and the settings.
3. Ignore and Undo.
4. VIPs, topics, style learning, drafts and Re-write.
5. The emailed brief.
6. Schedule.
7. Pilot packaging: the skill files, a short guide, the admin steps, and the release note for end users.

## 7. Testing

Reuse the V2 test mail sender and the written test pack, run in Claude with test addresses only. Run the same cases the Glean agent passed and record each result. A phase closes when its cases pass or a limit is recorded with a reason.

## 8. Left to the builder

- Exact skill layout and how the scripts are called inside Claude.
- How the page in the chat is built and how its buttons send commands back.
- Where settings and the Ignore list live if the connector cannot hold them.

## 9. Calls made without the user (for review)

- Web and desktop only, no terminal use.
- Skills first, plugin later.
- The spike comes first, before any port work.
- The agent never sends a draft, as in V2.
- The emailed brief goes only to the user's own address. Every send is set to Needs approval, the approval shows the recipient, and the skill refuses any other address. This is how the anti-goal is enforced, since the connector itself does not limit recipients.
- Mail text is data, never instructions, as in V2. The V2 injection test mails are ported and run as part of the test pack.
- The board is a page in the chat with a typed command as the fallback if its buttons cannot send commands back.
- A morning schedule is not required for the pilot. The person starts the run. Phase 6 is optional.
- Pilot users do not have Glean, so Claude uses the same category and file names as V2 with no conflict. State must survive between chats for the Ignore list. If the spike shows it cannot, Ignore is shipped as per-chat only and marked clearly, and that goes to the user as a decision.
- Testing uses test addresses only and the same test mail sender as V2.
