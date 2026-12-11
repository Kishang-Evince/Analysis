# Make Ignore last, then mirror it in Outlook

Status: draft, waiting for approval. Builds on `2026-12-11-local-ignore-server-design.md`.

## Intent

Today an ignored card disappears from the page and returns on the next run, because the list lives only in that run's `board.json`. The reader expects Ignore to last. Two actions are needed:

1. Remember ignored conversations between runs, with no write access to the mailbox.
2. Later, mark the same mails in Outlook with a category, so the ignore also shows in Outlook and survives a new computer. This needs write access.

## Goals

- An ignored conversation stays off the board on later runs until a new message arrives in it.
- The reader does nothing extra. Ignore and Undo on the page update the memory at once, with no "done" needed.
- The memory is a plain file the reader can read and delete.
- Outlook category "Brief: Ignored" on ignored mails, set only after the reader approves, and removed on Undo (phase B).

## Non-goals

- No change to what counts as noise or as a card.
- No drafts, no emailed brief, no schedule.
- No sharing of the memory between people or computers in phase A.

## Anti-goals

- Hiding a conversation forever. A newer message in an ignored thread must bring it back.
- Writing to the mailbox without the reader's approval.
- Storing mail text. The memory holds only ids, a subject and times.

## Constraints

- Python standard library only.
- Phase A needs no connector write scope. Phase B needs Mail.ReadWrite and the connector's write tool set to Needs approval (already planned in the admin steps).
- The conversation key is the `cid` that `triage.py` prints for every row. It is stable for a conversation.

## Approaches

1. Local memory file (chosen for phase A). One JSON file in the user's home, `~/.claude/outlook-action-board/ignored.json`. Works today, survives new runs, but is per computer.
2. Outlook category only. Survives everything, but needs write access, cannot work for the pilot as it stands, and cannot be read from search results (they carry no categories), so the filter would have to read each mail.
3. Both (chosen overall): phase A now, phase B later, with the file as the fast path and the category as the durable mirror.

## Design

**Memory file.** `ignored.json` holds a list of entries: `cid`, `subject`, `ignoredAt` (ISO time), `latestSeen` (ISO time of the newest message when ignored). Written with the same atomic writer as `board.json`.

**Writing.** `board_server.py` appends an entry for every card that Ignore moves, and removes the entry on Undo. The typed commands (`render.py --ignore`, `--undo`) do the same, so both paths agree. The entry needs the card's `cid`, which every board card already carries.

**Reading.** A new step in `triage-board` (a script, `apply_ignored.py`) runs after `triage.py` and before classification. It drops rows whose `cid` is in the file and whose newest message is not newer than `latestSeen`. It counts them in `hidden`. A row with a newer message stays and is marked "New reply since ignored".

**Phase B.** When the reader says "done" or "apply", Claude reads `ignored.json` entries that have no `categorySet` flag, asks the reader to approve, sets category "Brief: Ignored" on the newest message of each conversation through the connector write tool, and records `categorySet`. Undo removes the category the same way. A failed write leaves the memory file as it is.

## Left to the builder

- Where `apply_ignored.py` finds the newest message time per `cid` (triage already knows it).
- File location override through an environment variable for tests.
- Wording of the "New reply since ignored" mark, reusing the existing text.

## Plan

Phase A (no admin needed):
1. Memory module and its tests: add, remove, load, atomic write, bad file handled.
2. The server and the typed commands write and remove entries. Tests with a temp home.
3. `apply_ignored.py` and tests: drops ignored rows, keeps a thread with a newer message, counts `hidden`.
4. Wire the step into the main skill's run steps and the zips, then a real second run to prove an ignored mail stays off the board.

Phase B (needs write access and your approval of the permission):
5. Probe P2 first: set and remove the category on one test mail.
6. The "apply" step in the skill with the approval card, and Undo.
7. A real run: ignore, apply, run again from a clean folder, see the category in Outlook.

## Open risks

- The memory file is per computer. A second computer starts with nothing.
- A cloud run cannot read the user's home folder. Phase A is for Claude Code on the user's computer.
- `cid` depends on the cleaned subject and people. If someone renames the subject, the ignore no longer matches and the thread returns once. Acceptable.
