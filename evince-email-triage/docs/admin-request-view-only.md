# Admin request: Microsoft 365 connector for Claude, view only (pilot)

Date: 2026-12-10. Status: draft for the user to send. Part of Milestone 0 in `evince-email-triage/docs/plan.md`.

## The decision we ask for

Turn on the Microsoft 365 connector in Claude for a pilot of 3 users, with every write tool blocked. People can only read their own mail and calendar through Claude. Nothing can be sent, changed or created.

Why view only first: it is the smallest permission that lets us test the board, the meeting prep and the commitments on real mail. Write access is a separate request later.

## What view only gives us and what it does not

Works with view only
- The board of what needs a reply, what we are waiting on, commitments and meeting prep.
- Reading the calendar for meeting prep and deadlines.
- The completeness check and all the rules.

Does not work until a later request
- Ignore and Undo (they set an Outlook category).
- Reply drafts and Re-write.
- The emailed brief (it sends a mail to the user's own address).
- Saving VIPs, topics and the writing style to a OneDrive file.

## Steps for us (the requester)

1. Confirm the 3 pilot users and that each uses a work or school account in your Microsoft Entra tenant. Personal Microsoft accounts are not supported.
2. Send the request below to the Claude organization owner and to the Entra administrator.
3. When the admins confirm, each pilot user connects their own account in Claude: Settings, Connectors, Microsoft 365, Connect.
4. Each pilot user runs the test: ask Claude "search my mail for test". It should return results.
5. Check that no write tool is offered in that chat. If one is, tell the owner.
6. Record the answers in the spike results table, then run the remaining probes.

## Steps for the Claude organization owner

1. Open Organization settings, then Connectors.
2. Find Microsoft 365 and enable it for the organization.
3. For every write tool listed under it (send mail, manage calendar events, create and update files), set Blocked.
4. Tell us when done.

## Steps for the Microsoft Entra administrator

1. Grant admin consent once for the tenant. Either sign in through Claude's connect flow as the administrator, or add the connector's app in the Entra admin center and grant consent there. Use the manual way if the administrator has no Claude account.
2. Consent to the standard read permission set only. Do not consent to the updated write permission set for now. Without it the write tools do not appear.
3. The role needed is Global Administrator, per Claude's main help article. A third-party guide also names Cloud Application Administrator, so the administrator should check which one their tenant accepts.
4. Tell us when done.

## What the admin should know

- Access is delegated. Claude acts as each user and can only reach what that user can already open in Microsoft 365.
- The connector can also reach files, SharePoint and Teams data the user can already see. We use mail and calendar only. If the admin wants those other areas limited, they should check the connector's permission list in Entra and tell us what can be narrowed.
- Claude cannot attach files to drafts and cannot send Teams messages.
- Per Claude's help center, from 9 Dec 2026 write tools that are still blocked by default switch on as Needs approval, unless an admin has set them to Blocked. Setting them to Blocked ourselves removes that risk.

## Message to send

> We would like to pilot Claude with the Microsoft 365 connector for 3 users, view only.
> 1. Claude organization owner: please enable the Microsoft 365 connector under Organization settings, Connectors, and set every write tool to Blocked.
> 2. Microsoft Entra administrator: please grant admin consent once for the standard read permissions only, and do not consent to the write permissions yet.
> Each pilot user then connects their own account. Access stays limited to what each user can already see. We will ask separately before any write access.

## To check on the live pages before sending

The permission names and the Blocked setting are taken from Claude's help center, which may change. Confirm on the live pages that the read-only consent is still offered on its own.

Sources: [Set up the Microsoft 365 connector](https://support.claude.com/en/articles/12542951-set-up-the-microsoft-365-connector.md), [Microsoft 365 connector security guide](https://support.claude.com/en/articles/12684923-microsoft-365-connector-security-guide.md).
