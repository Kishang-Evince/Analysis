# Variant 4: phases with KPI headers and scroll motion

Takes the Realiz services page's ideas: numbered phases, ghost numerals, a vertical rail, accordion detail, a sticky action bar. The day is a four-phase pipeline by due date: 01 Past due, 02 Due today, 03 Later, 04 No due date.

## Run

```bash
python3 docs/variants/phases/realiz.py docs/variants/phases/sample.json docs/board-phases.html
```

## Input

Board JSON, same schema as `board.json`. `sample.json` is synthetic demo data.

## Output

One self-contained HTML file. Read-only. Rail counts jump to each phase. The bottom bar links to the next card that has an Outlook link.

## Rules

- Each phase header has KPI tiles: Items, With Outlook link, How sure (only when a confidence value exists).
- Every card field is under "All fields".
- Phase rule: waiting-on-others is always Later. Other cards use the due date text.
- Motion: cards fade in on scroll only when JavaScript runs. Without JavaScript, or with reduced motion, everything is visible.

## Check

Every non-empty input value must appear in the output (same check as variants 1 to 3).
