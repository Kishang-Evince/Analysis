# Variant 2: linear digest

Due-date strip across the week, one generated lead line built from counts, then one column of numbered stories. Each story shows its ask as the headline and every field under "All fields". Commitments are a ledger. Meeting prep is a calendar block.

## Run

```bash
python3 docs/variants/digest/digest.py docs/variants/digest/sample.json docs/board-digest.html
```

## Input

Board JSON, same schema as `board.json`. `sample.json` is synthetic demo data.

## Output

One self-contained HTML file. Read-only. Native `<details>` only, no script.

## Rules

- Every card field is under "All fields".
- Stories keep reading order: must, waiting on your response, waiting on others, review.
- Lead line uses counts only. It adds no claims.
- Week strip shows every Dec day that appears in a due date, with item counts.

## Check

Every non-empty input value must appear in the output (same check as variant 1).
