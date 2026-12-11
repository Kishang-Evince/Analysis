# Interactive ignore through a local board server Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** One click Ignore and Undo on the phases-light board page, served from a local server in Claude Code, with the ignored list kept in `board.json`.

**Architecture:** A stdlib `http.server` process serves the board and four small endpoints. It reuses `apply_ignore` and `apply_undo` from `render.py` and rewrites `board.json` on every action, so typed chat commands and the page share one state. `phases_ui.render` gains an `interactive` flag that adds Select, an Ignore bar and an Ignored list.

**Tech Stack:** Python 3 standard library, plain JavaScript (`fetch`), unittest.

**Spec:** `docs/superpowers/specs/2026-12-11-local-ignore-server-design.md`

## Global Constraints

- Python standard library only.
- The server listens on `127.0.0.1` only, on a random free port (`port=0`).
- Every write needs the per-run token in the `X-Board-Token` header. A wrong Host header gets 403.
- A request body over 4096 bytes gets 413. Card numbers must be whole positive integers (not bool).
- The server reads `board.json` fresh on every request.
- With `interactive=False`, `phases_ui.render` output must not change.
- Ignore hides cards on the board only. No mailbox writes.
- Typed commands (`Ignore 3`, `Undo 3`) keep working.
- Commit by explicit path with `git commit -- <paths>`. Never commit `glean-agents/`, `board.json` in the repo root, or `claude-skills/dist/`.

## Calls made beyond the spec

- The spec listed Redo. `render.py` has no ignore redo (its redo is for drafts), so Redo is dropped. Ignore and Undo only.
- Page and server share a `rev` (a hash of the board file). A write with a stale `rev` gets 409, so a click on an old page cannot ignore the wrong card after numbers shift.

## Review Focus

- Two clicks in quick succession race on `board.json`: reads and writes sit behind one lock. Pinned in Task 1.
- A stale page ignores the wrong card after renumbering: stale `rev` gets 409, and the page reloads. Task 1 and Task 2.
- `board.json` missing or invalid: a clear 404 or 500 page, not a traceback. Task 1.
- A board with `gate` set to `refused` must not be served. Task 1.
- Another web page on the machine posts to the port: no token or wrong Host or a foreign `Origin` header gets 403. Task 1.

---

### Task 1: Server core

**Files:**
- Create: `claude-skills/brief-ui/scripts/board_server.py`
- Modify: `claude-skills/brief-ui/scripts/render.py` (add `prepare`, near `apply_ignore`)
- Test: `claude-skills/brief-ui/tests/test_board_server.py`

**Interfaces:**
- Produces: `render.prepare(data: dict) -> dict` (returns `co.order_cards(co.mark_vip_topics(co.join_people(data)))`).
- Produces: `board_server.make_server(workdir: str, token: str, host: str = '127.0.0.1', port: int = 0) -> http.server.ThreadingHTTPServer`. The run folder holds `board.json`.
- Produces: routes `GET /` (HTML), `GET /state` (JSON `{"ignored": [...], "rev": str}`), `POST /ignore` and `POST /undo` with JSON `{"numbers": [int, ...], "rev": str}`, `POST /quit`. Success is 200 JSON `{"ok": true, "rev": str}`. Errors: 400 bad body or numbers or unknown card, 403 token or Host or Origin, 404 no board, 409 stale `rev`, 413 oversize, 422 board refused by the gate.

- [ ] **Step 1: Write the failing tests** in `test_board_server.py`. A helper starts `make_server` in a thread on a temp folder holding a 4-card `board.json`. Tests: `test_get_root_returns_board_page`, `test_ignore_moves_card_to_ignored_and_writes_board_json` (card 2 leaves its section, `ignored` has one row, file changed), `test_undo_restores_the_card`, `test_post_without_token_is_403`, `test_wrong_host_header_is_403`, `test_foreign_origin_is_403`, `test_bad_numbers_are_400` (parametrize `"a"`, `[]`, `[0]`, `[1.5]`, `[true]`, `[99]`), `test_oversize_body_is_413`, `test_malformed_json_is_400`, `test_stale_rev_is_409`, `test_two_threads_ignoring_different_cards_both_land` (lock), `test_chat_edit_is_seen_on_next_get`, `test_missing_board_is_404`, `test_refused_gate_board_is_422`, `test_quit_stops_the_server`.
- [ ] **Step 2: Run** `cd claude-skills/brief-ui/tests && python3 -m unittest test_board_server -v`. Expected: FAIL, `ModuleNotFoundError: board_server`.
- [ ] **Step 3: Implement `prepare` in `render.py` and `make_server` in `board_server.py`.** Handler reads `board.json`, runs `render.prepare`, applies `render.apply_ignore` or `render.apply_undo`, writes `board.json` back with `json.dump(..., ensure_ascii=False)`. `rev` is the SHA-256 of the file bytes, first 12 hex chars. One `threading.Lock` around read, apply and write. `StructuralError` becomes 400 with its message.
- [ ] **Step 4: Run the tests.** Expected: all PASS.
- [ ] **Step 5: Commit** `git commit -m "feat(brief-ui): local board server with ignore and undo" -- <the three paths>`

### Task 2: Interactive page

**Files:**
- Modify: `claude-skills/brief-ui/scripts/phases_ui.py`
- Modify: `claude-skills/brief-ui/scripts/board_server.py` (call the new signature)
- Test: `claude-skills/brief-ui/tests/test_phases_design.py`

**Interfaces:**
- Consumes: Task 1 routes.
- Produces: `phases_ui.render(d: dict, interactive: bool = False, token: str = '', rev: str = '') -> str`. When interactive, each card has `input.pick[data-n]`, a bar `#igbar` with the text `Ignore 3, 5` and a button `#igbtn`, and a section `#ignored` listing each `ignored` row with a `button[data-undo]`.

- [ ] **Step 1: Write the failing tests** in `test_phases_design.py`: `test_default_output_is_unchanged_without_interactive` (compare `render(b)` with `render(b, interactive=False)` and assert no `class="pick"`), `test_interactive_has_one_checkbox_per_card`, `test_interactive_lists_ignored_rows_with_undo`, `test_interactive_embeds_token_and_rev_but_escaped`, `test_ignore_button_text_follows_selection` (the JS string builds `Ignore 3, 5` from the checked numbers; assert the JS contains the `X-Board-Token` header name).
- [ ] **Step 2: Run** `python3 -m unittest test_phases_design -v`. Expected: the new tests FAIL.
- [ ] **Step 3: Add the `interactive` branch** inside `render`. Select checkbox sits left of the card number; selected cards get `aria-selected`. The bar is fixed above the bottom bar and hidden until a card is picked. JS posts to `/ignore` or `/undo` with `X-Board-Token` and `rev`, reloads on 200, and on 409 reloads, on other errors writes the server message into `#igbar`. Styles stay inside the phases-light look.
- [ ] **Step 4: Run the whole `brief-ui` suite.** Expected: all PASS, including the seven existing phases tests.
- [ ] **Step 5: Commit** `git commit -m "feat(brief-ui): interactive select and ignore on the phases page" -- <paths>`

### Task 3: Launcher and skill text

**Files:**
- Modify: `claude-skills/brief-ui/scripts/board_server.py` (add `main()`)
- Modify: `claude-skills/brief-ui/SKILL.md`, `claude-skills/outlook-action-board/references/run-steps.md`
- Test: `claude-skills/brief-ui/tests/test_board_server.py`

**Interfaces:**
- Produces: CLI `python3 scripts/board_server.py --workdir DIR [--port 0] [--idle 1800]`. It prints one line, `{"url": "http://127.0.0.1:PORT/?t=TOKEN", "port": int, "pid": int}`, flushes, then serves. It exits after `--idle` seconds with no request.

- [ ] **Step 1: Write the failing test** `test_cli_prints_url_line_and_serves_then_quits`: start as a subprocess, read the first line, parse JSON, GET the URL (200), POST `/quit` with the token, assert the process exits.
- [ ] **Step 2: Run it.** Expected: FAIL, no `main`.
- [ ] **Step 3: Implement `main()`** with `argparse`. Token is `secrets.token_urlsafe(16)`. The page URL carries it as `?t=`; `GET /` with the right `t` serves the page, without it returns 403.
- [ ] **Step 4: Edit the skill text.** In `SKILL.md` add the Interactive step: start `python3 scripts/board_server.py --workdir "$TRIAGE_WORKDIR"` in the background, read the first output line, open the URL in the browser pane, and tell the reader that Select and Ignore are live. When asked to finish, POST `/quit` and read `board.json`. Keep the sentence that Ignore only hides cards. Run `claude-skills/tests` (the no-Glean-names test must still pass), then `python3 claude-skills/build_zips.py`.
- [ ] **Step 5: Run all suites** (`brief-ui`, `triage-board`, `claude-skills/tests`). Expected: all PASS.
- [ ] **Step 6: Commit** `git commit -m "feat(brief-ui): server launcher and skill steps for interactive ignore" -- <paths>`

### Task 4: Real run in the browser pane

**Files:** none changed. This is verification.

- [ ] **Step 1:** Copy `docs/variants/phases/sample.json` to a temp run folder as `board.json`.
- [ ] **Step 2:** Start the server in the background and capture its first line.
- [ ] **Step 3:** Open the URL in the Code tab browser pane. Tick two cards, press Ignore. Expected: the cards leave their sections, the Ignored list shows them, `board.json` has `ignored` rows and a raised `hidden`.
- [ ] **Step 4:** Press Undo on one. Expected: the card returns in its section and `board.json` agrees.
- [ ] **Step 5:** In the chat, run `python3 scripts/render.py ... --ignore 1`, then reload the page. Expected: the typed ignore shows on the page.
- [ ] **Step 6:** POST `/quit`. Record what happened, including any permission prompt, in the final report.

## Self-review notes

- Spec coverage: server, page, skill steps, limits and risks each map to Tasks 1 to 4. Redo is a stated deviation.
- Types: `make_server`, `render(..., interactive, token, rev)` and the route list are used the same way in every task.
- Proportion: the plan lists signatures and test names, with no function bodies.
