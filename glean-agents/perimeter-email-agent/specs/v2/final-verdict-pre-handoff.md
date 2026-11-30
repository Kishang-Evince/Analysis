# Final verdict: Outlook Action Board V2, pre-handoff

Draft agent `9953ac0a90ab49c9b72298bfd3b89815`. Published agent untouched.

## Overall

No open defects. One item needs your decision before handoff (KPI tiles, below), one is an accepted Glean limitation (Brief label, below). Everything else in the 27 original enhancements and the 24-Nov redesign is working as designed.

## The 27 original enhancements

| # | Feature | Status |
|---|---|---|
| 1 | Reply is not task completion | Working |
| 2 | My commitments | Working |
| 3 | Commitments by others | Working |
| 4 | Commitment status tracking | Working (Snoozed/Delegated still not offered, by design, no stored state) |
| 5 | One action card per thread | Working |
| 6 | Original ask + latest update | Working, now folded into one "Updates" line in both chat and email (24-Nov decision) |
| 7 | Multiple ask extraction | Working |
| 8 | Better semantic ask detection | Working |
| 9 | Action type detection | Working |
| 10 | Better due-date extraction | Working |
| 11 | Convert relative dates | Working. AS_OF_DATE test input removed by decision, the board's date is always today |
| 12 | Meeting-dependent deadlines | Working |
| 13 | Longer inbound lookback | Changed by decision: LOOKBACK_DAYS + READ_DAYS merged into one DAYS input (3, 7 or 14, default 7). You can no longer set a wider query window with a narrower evaluation cutoff, one value now does both |
| 14 | Morning briefing | Changed by decision: auto time-of-day switch removed, MODE is picked explicitly each run, default morning |
| 15 | End-of-day review | Changed by decision: same, explicit MODE pick required |
| 16 | Weekly outstanding review | Removed by decision: MODE weekly no longer exists |
| 17 | Per-recipient response tracking | Working |
| 18 | Substantive reply detection | Working |
| 19 | Out-of-office detection | Working |
| 20 | Auto-reply detection | Working |
| 21 | Acknowledgement vs answer | Working |
| 22 | Smart follow-up recommendation | Working |
| 23 | Draft follow-up | Working, now gated behind a CREATE_DRAFTS yes/no input, default no |
| 24 | Draft reply | Working, same gating as 23 |
| 25 | Tone and voice profile | Working, unchanged |
| 26 | VIP and topics lists | Working. A pill-splitting bug (run-on VIP/topic text) was found and fixed this session, live-verified |
| 27 | Calendar summary (meeting prep) | Working, now laid out as cards instead of markdown |

## The 24-Nov redesign, on top of the 27

- One shared renderer for chat and email (same cards, same look) — working, live-verified
- Live-board link rule: chat shows only "Open in Outlook", email shows only "Open in Glean Agent" — working, live-verified
- Batch Ignore (tick boxes, one approval for several cards) — working, tested
- Bulk Undo — working, tested
- Concise email (Original/Latest/More/Also folded into one line) — working
- Meeting prep and Commitments laid out as cards, no raw markdown — working
- "Left out of this brief" list, with subject and Outlook link per excluded mail — working

## Fixed this session

- VIP/topic line rendering as one run-on pill instead of separate chips — fixed, deployed, live-verified
- Cards whose analysis never ran (a previously-ignored thread re-surfacing) showing the literal text "not given" in every field, written by the model itself instead of left blank — fixed at the instruction level (`data_schema.md`, `SKILL.md`, the live `board-layout-v2` skill), deployed, not yet re-verified with a fresh run
- Unused skill zips `brief-render` and `board-widget` removed from the repo and the live skill list — confirmed clean on both sides

## Accepted limitation, no further work planned

The emailed brief opens a second "Brief" canvas card in chat, alongside "Action Board". This is Glean's own fixed Auto-mode behavior for a sub-agent that produces a file, confirmed with Glean's own assistant. Four rename attempts (sub-agent name, output filename, HTML title tag, telling the model not to narrate) all had no effect. No lever left on our side. Decision: accepted, no support ticket.

## Resolved

**KPI tiles.** The approved 24-Nov spec said tiles were removed, but the build never dropped them. Client decision 2026-11-30: keep the tiles, they work correctly. The spec and test checklist are corrected to match (`redesign-24nov-spec.md` section 11).

Nothing else is outstanding. The agent is ready to hand off.
