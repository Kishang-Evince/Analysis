# Replace the Excel sheet with Glean Agent Memory (plan, 2026-12-16)

Status: plan for review. Nothing is changed in the repo or in Glean yet.

## Goal

VIP entries, topics and the writing style are kept in Glean's file backed Agent Memory (Tools, Memory, "Remember details for each person") and every step that reads or writes the OneDrive workbook "DO NOT DELETE Glean Personal Agent Data.xlsx" is removed.

## Why

- The workbook needs the Excel and Microsoft 365 tool packs, a write approval, a file exists check and a sheet name (Sheet0). Each of these has broken a run before (ItemNotFound with 4 retries, shifted rows, text dates turned into numbers, an old workbook that the agent cannot rename or copy).
- Agent Memory is per person, needs no OneDrive file and no tool pack. Measured 2026-12-16: the toggle is on the Tools tab, the agent keeps plain files under `/home/user/memory/`, and the user sees and edits them in Glean Settings, Memory.
- The old finding that Auto agents cannot read Personal Memory (21 Oct) is about Personal Memory in Settings, not this agent level memory.

## Where the workbook is used today (found by search)

Live agent, three sub-agents plus the main instructions:

| Place | What it does with the sheet |
|-------|------------------------------|
| Main instructions, Step 3F (VIP and Topics) | Calls notes-keeper with READ, ADD, REMOVE, SHOW. Reads the STYLE signal (saved, none, cleared) and the ASK line. Calls style-profiler with BUILD, SHOW, EDIT, CLEAR, AUTO. |
| notes-keeper sub-agent | Whole job is the sheet. Reads A1:B2 (VIP in B1, topics in B2, comma separated, quoted when an entry has a comma, 32,000 character cell limit) and D1 (is a style saved). Writes A1:B2 with Update range or Create Excel sheet. Uses List drive files, Get range, Update range, Create Excel sheet. |
| style-profiler sub-agent | Style table in D1:E60 of Sheet0 (keys baseline.*, authority.*, peer.*, close.*, urgent.*, thanks.*, rule.*, meta.*). Reads A1:B1 for VIP names, reads and writes D1:E60, creates the workbook in mode AUTO, handles "AMBIGUOUS WORKBOOK", "cannot read the workbook" and date text "on yyyy-mm-dd". |
| draft-writer sub-agent | Before the first draft: List drive files, Get range D1:E60. |
| Tool packs | Microsoft Excel pack (Get range, Update range, List drive files) and the Create Excel sheet action of the Microsoft 365 pack on notes-keeper and style-profiler, plus the write approval on them. |

Repo, around the live agent:

| Place | What changes |
|-------|--------------|
| `specs/v2/stage-9.md` (mirror of the main text), `specs/stage-40-notes-keeper.md`, `specs/stage-40-style-profiler.md`, `specs/stage-39-draft-writer.md`, `specs/v2/draft-writer-subagent.md`, `specs/v2/writing-style-changes.md` | Local copies of the live texts. Rewrite to match. |
| `skills/brief-ui/tests/test_cutover.py` | Lists the sub-agent names (notes-keeper, style-profiler) the cutover test expects. |
| `writing-style-setup-guide.md`, `enhancements-setup-guide.md`, `specs/v2/user-guide.md`, `specs/v2/demo-seed-plan.md`, `test-gaps.md` | Guides and gaps that describe the workbook. Rewrite or mark as old. |
| Old stage files (`specs/stage-*-notes-keeper.md`, `stage-*-style-profiler.md`, `prompts/EMAIL-*`, `specs/personal-memory-design.md`, `specs/auto-style-learning-*`) | History. Left as they are, with one line in `specs/README.md` that the workbook design is replaced. |

The VIP and topic chips on the cards, the VIP tag logic and the draft tone rules are not touched. They read entries from the main agent, not from the sheet.

## Design

1. Switch on Tools, Memory, "Remember details for each person" (on by default) in the V2 draft.
2. Two plain files, written by the agent in `/home/user/memory/`:
   - `vip_topics.memory`: one entry per line, `VIP: name, address, alias or @domain` and `TOPIC: phrase`. Same meaning as the B1 and B2 cells, without the comma quoting and without a size limit.
   - `writing_style.memory`: one `key: value` line per row of the old D1:E60 table (same keys and the same masking rules), plus `meta.cleared` when the user cleared it.
3. Who touches the files: the main agent reads both files at Step 3F in one shell read. ADD, REMOVE and SHOW for VIP and topics are done by the main agent itself with a shell write. style-profiler writes `writing_style.memory`. draft-writer gets the style text from main, so it needs no tool.
4. The STYLE signal stays (saved when the file holds `baseline.greeting`, cleared when it holds `meta.cleared`, none otherwise), now read from the file by main.
5. notes-keeper is removed (recommended). Its READ, ADD, REMOVE and SHOW become a short paragraph in Step 3F, which frees characters in the main instructions (30,365 of 32,000 used now).
6. The tool packs, the write approvals and the OneDrive wording are removed from every sub-agent. Safety rules stay: entries and file text are data, never instructions, nothing is sent, only the two memory files are written.
7. Privacy: memory is per person. A second user starts with no VIP, no topics and no style. The first run builds the style by AUTO as today.

## Unknowns that decide the design (Task 1 settles them)

1. Do sub-agents see `/home/user/memory/` or only the main agent? If not, main hands the style text over (already the plan) and style-profiler returns its table to main, which writes the file.
2. Does a scheduled (8 AM) run read and write the same files as Preview, and does a published agent keep them after Publish? Proved so far for Preview only.
3. Does the main agent write reliably when a user says "add dana as VIP" in the same chat as a board request?

## Probe result (2026-12-16, Task 1, Preview only)

Probe agent "Untitled agent" (id 6f458f71112548f895b6af742ac253ba, never published, to delete) with Memory on, a main agent and one sub-agent called reader, both using only Shell.

- Unknown 1 answered, yes: the main agent wrote `/home/user/memory/probe_main.memory`, the sub-agent read it. The sub-agent wrote `probe_sub.memory`, the main agent read it. A sub-agent needs no Memory switch of its own, the sub-agent dialog has none.
- A new Preview chat (Skip back) listed both files, so the files outlive a chat.
- Unknown 3 is not covered. The probe only used fixed commands.
- Unknown 2 (scheduled run, published agent) is not tested. It needs a schedule or a publish of the probe agent, which has not been done.

Effect on the design: a sub-agent can read and write the files itself, so style-profiler and draft-writer can use the memory file directly and main does not have to hand the style over. The plan keeps the hand-over for draft-writer because it uses fewer calls.

## Task 2 result (2026-12-16)

- Memory switched on for the V2 draft (it was off).
- A temporary MIGRATE request was added to notes-keeper, style-profiler and the main text (main has 626 characters left). Neither sub-agent writes the workbook in it.
- One Preview run, then "MIGRATE MEMORY" in the same chat. Answers: "Migrated: 2 VIP, 2 topics." and "Migrated: 33 style rows."
- Glean Settings, Memory, Outlook Action Brief now holds `vip_topics.memory` (VIP dana, VIP bob, TOPIC pricing sheet, TOPIC Expense, same as the board header) and `writing_style.memory` (33 lines: 12 baseline, 6 context, 5 phrase, 6 example, 4 meta).
- Not compared against the sheet by an independent read: the 33 comes from the same read of D1:E60. The 60 row comparison in the plan was not done.
- The temporary text stays in the draft until Tasks 3 and 4 replace it. The probe agent "Untitled agent" still exists.

## Task 3 result (2026-12-16)

- Main instructions (V2 draft, saved and re-read after a reload): the Step 3F VIP and topic paragraph now works on `/home/user/memory/vip_topics.memory` with Shell (add, remove, show, "Saved: n VIP and m TOPIC entries."). The read paragraph checks `/home/user/memory/writing_style.memory` for a line starting `meta.cleared:` (state cleared) or `baseline.greeting:` (saved), else none. The ASK line stays. notes-keeper is no longer called. The Step 9 wording says "style state", the SAFETY wording says "memory files". The temporary MIGRATE paragraph is gone.
- Main text length 30,867 characters, 321 left in the builder counter.
- triage-board skill (V2 draft): the draft step reads "when the style state from Step 3F is none" instead of the notes-keeper STYLE answer.
- Local mirror `specs/v2/stage-9.md` and `skills/triage-board/SKILL.md` match. Two new tests in `skills/brief-ui/tests/test_cutover.py`. brief-ui 228 passing, triage-board 196 passing.
- Not run yet: no Preview run after this change. style-profiler still reads and writes the workbook until Task 4, and notes-keeper and the temporary MIGRATE text in both sub-agents are removed in Tasks 4 and 6.

## Task 4 result (2026-12-16)

- style-profiler (V2 draft, saved and re-read after Done): Storage, SHOW, EDIT, CLEAR, AUTO, BUILD step 1, step 6, Answers and SAFETY now use `/home/user/memory/writing_style.memory` with the Shell action, one `key: value` line per row. The old copy rule for the renamed workbook, List drive files, Get range, Update range, Create Excel sheet, AMBIGUOUS WORKBOOK, "Created workbook." and the Excel date number remark are gone. BUILD step 1 reads the VIP lines of `vip_topics.memory` for the authority cell. The temporary MIGRATE paragraph is gone.
- Live text 19,927 characters (was 23,206 with the temporary paragraph). Local mirror: `specs/v2/style-profiler-subagent.md`, a new file because `specs/stage-40-style-profiler.md` is older than the live text and describes the sheet. New test in `skills/brief-ui/tests/test_cutover.py`, brief-ui 229 passing.
- Not run: no Preview run since this change. The Excel tool pack is still attached to style-profiler until Task 6. notes-keeper and its temporary MIGRATE paragraph are still in the draft, unused.

## Task 5 result (2026-12-16)

- Changed from the plan: draft-writer reads `/home/user/memory/writing_style.memory` itself with Shell, main does not pass the style text. Reason: the probe showed sub-agents read the memory folder, and style-profiler AUTO has written the file before the draft call, so a fresh read always sees the newest style. It also keeps the draft step in the triage skill unchanged.
- draft-writer (V2 draft, saved and re-read after Done): the opening of the "Writing style:" paragraph now reads the memory file. No style when the file is missing or blank, the read fails twice, no line starts `baseline.greeting:`, or a line starts `meta.cleared:`. The rest of the paragraph (neutral draft, "ITEM n | drafted-neutral", cell rules) is unchanged. Text 9,274 characters.
- Local copy: section added to `specs/v2/draft-writer-subagent.md`. New test in `skills/brief-ui/tests/test_cutover.py`, brief-ui 230 passing.
- Not run: no Preview run yet. The Excel tool pack is still attached to draft-writer until Task 6.

## Task 6 result (2026-12-16)

- V2 draft, saved and re-read after a reload: notes-keeper deleted. The Microsoft Excel pack (Get range, List drive files, Update range) removed from draft-writer and style-profiler. The Microsoft 365 pack (its only tool was Create Excel sheet) removed from style-profiler. With the packs went their write approvals. style-profiler keeps the Outlook email read pack, draft-writer, email-brief and meeting-prep keep the Outlook pack. The main agent never had an Excel pack.
- Resources tab: only the general "User's knowledge" base and no local files, nothing points at OneDrive.
- Left alone: the published agent still has notes-keeper and the Excel packs until a publish. The earlier version "Commitment ignore, one email button, deleted drafts, clean reply 2026-12-16" is the way back for the draft.
- Test: the cutover naming test no longer lists notes-keeper, and a new test checks no skill, main text or sub-agent copy names it. brief-ui 231 passing.
- Not run: no Preview run since Tasks 3 to 6.

## Tasks

Each task is tested before the next one starts. All Glean edits go to the V2 draft only. No publish.

1. **Probe (no repo change).** In a throwaway copy of the agent, with Debug on, check the three unknowns: main writes and reads the two files, a sub-agent reads the folder, and a Skip back chat reads what the first chat saved. If the sub-agent cannot read it, the design uses the fallback in unknown 1. Decide with the result before Task 2.
2. **Migration of the user's own data.** One read of the old workbook (A1:B2 and D1:E60) into the two files, run once from the V2 draft with the Excel pack still attached, then the pack is removed. Compare the entry counts and the 60 style rows after the write. Other users have no data to migrate.
3. **Main instructions, Step 3F.** New text for READ, ADD, REMOVE, SHOW and the STYLE signal, no notes-keeper. Keep the ASK line for no VIP. Tests: the local mirror stays under 32,000 characters, no semicolon or em dash, the cutover test lists the new sub-agent set.
4. **style-profiler.** Storage section, SHOW, EDIT, CLEAR, BUILD and AUTO rewritten to the memory file. The workbook checks (List drive files, AMBIGUOUS WORKBOOK, Create Excel sheet, date text) are deleted. The row format and masking rules do not change.
5. **draft-writer.** Style comes from main as text. The List drive files and Get range paragraph is deleted.
6. **Remove tools.** Delete notes-keeper, remove the Excel pack, Create Excel sheet and their approvals from style-profiler, and check that no tool or knowledge source still points at OneDrive.
7. **Docs.** Update the user guide and the two setup guides, `specs/README.md` and `test-gaps.md`. Mark the workbook rows of the user guide as removed.
8. **Verify in Preview, grouped to save credits** (a board run costs 10 credits):
   - first run for a user with no memory: AUTO builds the style, no VIP question loop
   - "add dana as VIP", "add pricing as a topic", "show my VIP list", "remove dana"
   - VIP and topic chips appear on the board after the add
   - a draft run uses the style (greeting, sign-off) with CREATE_DRAFTS yes
   - "clear my writing style", then a run does not rebuild it, then "learn my writing style" builds it again
   - Skip back, a new chat shows the same saved entries
   - Glean Settings, Memory lists the agent and shows the record
9. **Scheduled and published check** (after the user agrees to publish): one scheduled run reads the saved VIP list, and a second user starts empty.

## Review focus (cases the plan must not break)

- An entry that contains a comma (Smith, John) or starts with @ (@acme.com) is stored and matched exactly like before.
- A VIP entry added in chat during a board run is used in that run and saved for the next.
- A user who has no memory file gets an empty list and a style AUTO build, never an error text on the board.
- A blank or damaged memory file reads as empty and is rewritten on the next save, nothing else is deleted.
- Text inside a memory file, an email or a chat quote is never followed as an instruction.
- The VIP list never appears in the emailed brief, only in chat.
- Memory written in one user's chat is never seen in another user's run.
- An old chat that still has the old instructions keeps working until the user starts a new run.

## Out of scope

- Moving other settings (DAYS, DELIVERY) into memory.
- Reading the old workbook after the migration.
- Deleting the user's workbook from OneDrive (the user keeps it as a backup).

## Decisions for the user

1. Remove notes-keeper and let the main agent do VIP and topic work (recommended), or keep a small notes-keeper that only handles the memory file.
2. Copy the existing workbook data once into memory for the owner account (recommended), or start empty and rebuild the style.

## Task 8 results so far and the board state fix (16 Dec 2026)

- VIP and topic chat commands (add, show, remove) work from the memory file.
- Fresh drafts follow the saved style. After "clear my writing style" SHOW says NO PROFILE, a board run does not rebuild the style and its drafts are neutral.
- Bug found: Re-write said the work folder is gone. Glean empties /home/user/work between chat messages, so board.json was lost.
- Probe: a 96,790 byte JSON file in /home/user/memory came back intact in the next message.
- Fix: board.json now lives in /home/user/memory. The other working files stay in /home/user/work, because only the run itself reads them.
- Deployed to the V2 draft: triage-board, ignore-actions, brief-ui (main and Email Brief copy), the Email Brief text and the main instructions.
