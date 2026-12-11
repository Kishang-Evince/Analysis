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

## Claude Code route (the pilot as it runs now)

The pilot users work in Claude Code, so the skills are folders, not uploads.

1. Each user unzips the six zips into `~/.claude/skills/`, so every skill is a folder with a `SKILL.md` at the top. The pilot guide says how.
2. Claude Code needs Python 3 on the user's computer. The scripts use only the standard library.
3. The interactive board starts a small server on the user's own computer, bound to 127.0.0.1 only. It needs no firewall change and nothing leaves the computer. Claude Code asks permission the first time it starts it.
4. Artifacts and cloud routines are not needed for this version.

Hand the users `pilot-guide.md`. The release note stays a draft until the owner approves it.

## Later (write access)

Drafts, Ignore, Undo and the emailed brief need Mail.ReadWrite, and Mail.Send for the brief. Set the write tools to "Needs approval". Ask for this only after the pilot works.
