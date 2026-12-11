# Daily brief pilot guide

For the three pilot users. This version is read only. It never sends mail, never creates drafts and never changes your mailbox.

## Before you start

1. Use Claude Code (the desktop app). The interactive board needs it.
2. Connect your Microsoft 365 account in Claude Code (Settings, Connectors). The Claude owner and the Entra admin set this up first, see the admin steps.
3. Put the six board skills in your Claude Code skills folder. Unzip each zip from the pilot folder into `~/.claude/skills/`, so each skill is its own folder with a `SKILL.md` at the top. The skills are outlook-action-board, triage-board, brief-ui, ignore-actions, board-layout and meeting-prep.

## Run the board

1. Open a new Claude Code session and ask: "Run my Outlook action board".
2. Claude reads your Inbox and Sent Items from the last 7 days and your calendar. It then shows the board page.
3. Say "Make the board interactive" to get one-click Ignore (see below).

## Read the board

- The side panel has six summary pills: Must do today, Awaiting you, Waiting on others, Review quickly, Commitments and Meeting prep. Each shows how many items it holds. Click one to jump to its section.
- Each card shows who, the subject, what you need to do, why it is there, the due date and how sure the board is. Open Details for the rest. The round arrow button opens the original mail in Outlook.
- A red chip means the due date has passed. A yellow chip means due today.

## Ignore a card

1. In the interactive board, tick the Select box on one or more cards.
2. Press Ignore in the bar that appears. The cards leave their sections and appear in the Ignored list.
3. Press Undo in that list to bring a card back.

Ignore only hides cards on this board. Nothing changes in Outlook, and the card can come back on the next run. You can also type "Ignore 3" or "Undo 3" in the chat. Reload the page after a typed command.

When you finish, tell Claude you are done and it stops the board server. It also stops by itself after 30 minutes without use.

## What this version does not do

- No reply drafts, no emailed brief, no scheduled run and no saved VIP or topic lists. These need write access to your mailbox and are planned for a later round.
- Ignore does not last across new runs yet.

## If something goes wrong

- The page does not open: Claude gives you the address. Open it in a browser on the same computer.
- "Could not reach the board server": ask Claude to start the board again.
- A card is missing: ask Claude why. It can list what was left out and the reason for each mail.
- The numbers look wrong: reload the page. If a card changed since you opened it, the board reloads by itself.

## Tell us what you think

After your first board, note which cards you would act on, which were noise and which you expected but did not see. Send this to the pilot owner.
