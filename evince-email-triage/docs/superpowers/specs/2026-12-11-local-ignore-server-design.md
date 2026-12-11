# Interactive ignore through a local board server

Status: draft, waiting for approval.

## Intent

The pilot runs in Claude Code only. The board page should let the reader tick cards and press Ignore, the way the Glean board did, with no pasting and no sending in between. Today the phases board is read only and its page cannot reach the session. We tried the inline widget route (a button that fills the message box). It forces a plain, narrow design and still needs a send, so we choose a small local server instead.

## Goals

- One click Ignore, Undo and Redo on the phases-light page, in the Code tab browser pane.
- The ignored list lives in `board.json` in the run folder, the same place the typed commands use. Claude reads it on its next turn, so chat and page stay in step.
- The page keeps the phases-light design exactly. Controls appear only when the page is served by the server.
- Typed commands (`Ignore 3`, `Undo 3`) keep working and show up on the page after a reload.

## Non-goals

- No mailbox writes. Ignore only hides cards on the board. Setting the Outlook category waits for write access.
- No drafts, no emailed brief, no schedule.
- No support outside Claude Code. A static file or a claude.ai artifact stays read only.

## Anti-goals

- A server that other people or other web pages on the machine can drive.
- A page that shows an ignored card as ignored while `board.json` says otherwise.

## Constraints

- Python standard library only. The skills run in sandboxes where extra packages are not guaranteed.
- Listen on `127.0.0.1` only, on a random free port.
- Every write needs a per-run token (in the page URL, sent as a header). Reject any request whose Host header is not the local address. Reject bodies over 4 KB and numbers that are not whole positive integers.
- The server reads `board.json` fresh on every request, so changes made by chat commands appear without a restart.
- Evidence it can work: the browser pane already opened a local decision page at `127.0.0.1` earlier in this project.

## Approaches considered

1. Inline widget that fills the message box (`sendPrompt`). Stays inside the chat, no server. Costs: plain 680px design, one extra send per action, and Claude cannot read widget state. Rejected for design and friction.
2. Local server (chosen). Keeps the design, one click, state in a file Claude already reads. Costs: a server start per run and a permission prompt for it.
3. Published artifact with its own database. Rejected: the chat could not be sure to read it, and you ruled it out.

## Design

Three parts.

**Server** (`claude-skills/brief-ui/scripts/board_server.py`). Starts with `--workdir` (the run folder). Prints one line with the URL and token. Endpoints:
- `GET /` renders the board with `phases_ui.render(data, interactive=True, token=...)`.
- `POST /ignore`, `/undo`, `/redo` take `{"numbers": [3, 5]}` and call the existing `apply_ignore`, `apply_undo` and redo logic in `render.py`, then write `board.json`.
- `GET /state` returns the ignored list as JSON.
- `POST /quit` stops it. It also stops after 30 minutes with no request.

**Page** (`phases_ui.render(..., interactive=True)`). Adds a Select checkbox to each card, a bar that shows "Ignore 3, 5" with an Ignore button, and an Ignored list with Undo per item and Redo. Buttons call the endpoints with `fetch` and reload the page. With `interactive=False` the output is unchanged.

**Skill steps** (`brief-ui/SKILL.md`). After the board is written: start the server in the background, open its URL in the browser pane, and tell the reader the page now has Select and Ignore. When the reader says they are done, or asks, stop the server and read `board.json` for the final ignored list.

## Left to the builder

- Exact markup and styling of the selection bar and the Ignored list, inside the phases-light look.
- How the skill finds the server URL (read the first line of its output).
- Idle timeout value and port choice.

## Plan (test first, one step at a time)

1. Server core with tests: ignore and undo change `board.json`; bad token gives 403; wrong Host gives 403; bad body gives 400; oversize body gives 413; the page has controls only when interactive.
2. Interactive page markup in `phases_ui.py` behind `interactive=True`, with tests that the default output is byte for byte what it is now.
3. Skill text in `brief-ui/SKILL.md` and `run-steps.md`: start, open, stop. Rebuild the zips.
4. A real run: start the server on a real board, open it in the browser pane, tick two cards, press Ignore, confirm `board.json` and the page agree, then Undo.
5. Commit by path (this project only).

## Open risks

- The pane or sandbox may refuse to open the URL. Fallback: print the URL for the reader to open in a normal browser.
- The permission prompt for starting a background server may appear each run.
