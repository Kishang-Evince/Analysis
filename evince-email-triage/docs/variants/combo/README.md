# Variant 1: combined board

Bento summary (size follows priority), triage tabs (Open, Later, Reference), two-pane review (list left, full card right).

## Run

```bash
python3 docs/variants/combo/combo.py docs/variants/combo/sample.json docs/board-combo.html
```

## Input

Board JSON in the same schema as `board.json` (`asOf`, `vipLine`, `must`, `waitingYou`, `waiting`, `review`, `commitments`, `meetings`, `summary`).
`sample.json` is synthetic demo data.

## Output

One self-contained HTML file. Read-only. No write actions. JavaScript only switches tabs and selects a card.

## Rules

- Every card field is in the detail pane.
- Open tab: must, waitingYou, review. Later tab: waiting. Reference tab: commitments and meeting prep.
- Open list sorted: past due, then due today, then the rest, in reading order.

## Check

Every non-empty value in the input must appear in the output. The check skips `cid`, `overdue`, `vip`, `action` and `ownership` values, and the values High, Medium and Low.
