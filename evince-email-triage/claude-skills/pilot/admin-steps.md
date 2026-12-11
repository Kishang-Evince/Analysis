# Admin steps for the view-only pilot

For the Claude owner and the Microsoft Entra admin. Everything here is read only. Nothing can send mail, create drafts or change the mailbox.

## 1. Claude settings

1. Settings, Capabilities: turn on "Code execution and file creation". The skills run Python scripts.
2. Turn on Skills for the pilot group (Settings, Skills). Upload the six zip files from `claude-skills/dist/`: outlook-action-board, triage-board, brief-ui, ignore-actions, board-layout, meeting-prep.
3. Settings, Connectors: add Microsoft 365 for the pilot group.

## 2. Microsoft Entra consent (read scopes only)

Grant admin consent for these delegated permissions and nothing more: Mail.Read, Mail.Read.Shared, Calendars.Read, Files.Read.All, Sites.Read.All, and the Teams and meeting read scopes. Do not grant Mail.Send, Mail.ReadWrite, Calendars.ReadWrite or Files.ReadWrite.

## 3. Check

Each pilot user connects their own Microsoft 365 account, then asks Claude: "Run my Outlook action board". Expected: a board page with Waiting on others, Review quickly and Commitments, and the note "View only".

## Later (write access)

Drafts, Ignore, Undo and the emailed brief need Mail.ReadWrite, and Mail.Send for the brief. Set the write tools to "Needs approval". Ask for this only after the pilot works.
