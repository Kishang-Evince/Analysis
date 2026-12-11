# Variant 3: focus deck

One card at a time, full width. Progress dots, a counter and a bar show position. Previous and Next buttons and the arrow keys move through the queue. Wrap-up below the deck holds commitments and meeting prep.

## Run

```bash
python3 docs/variants/focus/focus.py docs/variants/focus/sample.json docs/board-focus.html
```

## Input

Board JSON, same schema as `board.json`. `sample.json` is synthetic demo data.

## Output

One self-contained HTML file. Read-only. Script only moves between cards.

## Rules

- Every card field is on its card.
- Card order: must, waiting on your response, waiting on others, review.
- Open in Outlook shows only when the card has a link.

## Check

Every non-empty input value must appear in the output (same check as variants 1 and 2).
