# Outlook Action Board V2: plan to make a run faster

Written 4 Dec 2026. Status: draft, waiting for the user's review. Nothing here is built or uploaded yet.

Goal: cut run time (18 to 25 minutes today) and credits (about 10 per run) without losing accuracy. Rule as before: plan and test locally first, one upload, one timed run.

## 1. Where the time goes today

Seen in the traces of the 4 Dec runs:

- The board check refuses the board 2 to 4 times per run. Each retry is a full model turn over about 120 rows. This is the biggest cost.
- About 12 full messages are read one by one with Get email message, each a separate model turn.
- Up to 8 meeting prep sub-agent calls, one per meeting.
- A paging cursor expired once and the inbox query restarted from page one.
- Run 3 failed at the drawing step: the model wrote malformed tool calls and stopped, so no brief was sent.

## 2. What Glean says (asked in Glean chat on 4 Dec)

Documented by Glean:

- Fast mode is meant for simple work, Thinking for complex multi-step work. No speed or credit figures are published for any model.
- Programmatic Tool Calling lets the agent run several tool calls from code without a model turn for each one, which cuts time and tokens. It needs GPT 5.4 or later, must be enabled for the deployment, and the Outlook read tools must be on its allowlist (an admin setting).
- A sub-agent runs in its own context. No fixed charge per sub-agent call is documented. Ordinary tool calls in one step are not guaranteed to run in parallel.
- Pass each step only the fields it needs.

Glean's advice, not documented: fix the board check retries first, make the drawing step fixed and retry only the drawing on failure, batch message reads, batch meeting prep, keep context lean, and test Fast mode last because it is the biggest risk to accuracy.

## 3. Planned changes, in order

| # | Change | Expected gain | Where | Test first |
|---|---|---|---|---|
| S1 | The board check prints the refused rows only, and the agent patches only those rows in board.json, never rewrites the whole board. Rule in the triage skill text | Fewer and shorter retries | Board check, triage skill text | A refused board lists only the bad labels and a patched board passes |
| S2 | The triage script prefills the fixed fields of each card (cid, subject, sender, dates, link) so the model writes only the judgment fields (bucket, reason, what to do, due). To check first: which fields the refusals of the 4 Dec runs were on | Fewer refusals | Triage script, board check | A prefilled row passes the check with only the judgment fields added |
| S3 | Meeting prep: one sub-agent call with all meetings that need prep, or 2 to 3 batches. Meetings with no related mail or open item are skipped and read "nothing to prep" | Up to 7 fewer sub-agent calls | Main instruction, meeting prep sub-agent | Direct sub-agent test with 8 meetings, no board run |
| S4 | Drawing step: the render script takes the checked board file as is. On failure the agent retries the drawing only, never rebuilds the board | Fewer failed runs like run 3 | Brief layout skill text | A render test from a saved board file |
| S5 | Check whether Programmatic Tool Calling is active in the run traces. If it is, batch the full-text reads and paging. If not, ask the admin | Fewer model turns for reads | Admin setting, then main instruction | Trace check only |
| S6 | Comparison run in Fast or default reasoning mode, after S1 to S5 | Unknown, accuracy risk | Agent setting | The timed run below |

Main instruction has 340 characters left. S3 and S5 may need room there, take it from wording that S1 and S2 make unnecessary.

## 4. How we measure

- Baseline: run 4 of 4 Dec (time, credits, number of board check refusals, cards per section).
- After the upload: one timed run on the same mailbox. Compare time, credits, refusals, and the brief card by card. Any lost card or wrong bucket is a failure, whatever the time saved.
- S6 is a separate run, the mode is set back afterwards.

## 5. Not in this plan

- Fewer days of mail per run (incremental reading). Glean suggested it, but it changes what the board covers and needs a client decision.
- Changing the model.
