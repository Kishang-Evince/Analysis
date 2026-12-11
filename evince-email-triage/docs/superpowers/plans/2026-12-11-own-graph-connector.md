# Own Graph Connector Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A local MCP server with a few narrow Microsoft Graph write tools, so the board can mirror Ignore in Outlook, create and rewrite reply drafts, and mail the brief to the reader.

**Architecture:** A stdio JSON-RPC server (`server.py`) dispatches to a tool table (`tools.py`). Tools call a small Graph client (`graph.py`) that gets its token from `auth.py` (device code sign-in, refresh). Files live under `~/.claude/outlook-action-board/` through `store.py`. The safety rules sit in `tools.py`, so they hold whatever the skill asks.

**Tech Stack:** Python 3.14 standard library only (`urllib`, `json`, `http.server` for the test fake), `unittest`.

**Spec:** `docs/superpowers/specs/2026-12-11-own-graph-connector-design.md`

## Global Constraints

- Standard library only. No `mcp` and no `msal`.
- Category name is exactly `Brief: Ignored`.
- Send goes only to the signed-in address and only when `allowSend` is true in `graph-config.json`.
- Never log or return a token, a client secret or a mail body.
- Token file mode `0600`. Config and token files written atomically.
- Home folder is `~/.claude/outlook-action-board/`, overridable by the environment variable `BOARD_HOME` for tests.
- No em dash and no semicolon in any written document or message text.

## Review Focus

- A message id containing `=`, `/` or `+` is url-quoted in every Graph path.
- A message that already has other categories keeps them, and the ignore category is never added twice. Clearing removes only the ignore category.
- `brief_update_draft` on a message that is not a draft is refused and nothing is patched.
- An expired or revoked token gives a plain "sign in again" error and the server keeps running. No token appears in any output.
- A malformed or oversized JSON-RPC line gets an error reply and the loop continues.

---

### Task 1: Protocol loop and tool table

**Files:**
- Create: `connector/board_graph_mcp/server.py`, `connector/board_graph_mcp/__init__.py`
- Test: `connector/tests/test_server.py`

**Interfaces:**
- Produces: `handle(msg: dict, tools: dict) -> dict | None` and `run(stdin, stdout, tools) -> None`. A tool is `{"description": str, "schema": dict, "write": bool, "fn": callable(args: dict) -> dict}`.

- [ ] **Step 1: Write the failing tests** in `test_server.py`: `test_initialize_returns_server_info_and_tools_capability`, `test_tools_list_names_and_marks_write_tools`, `test_tools_call_returns_text_content_of_json_result`, `test_unknown_tool_returns_error_result`, `test_tool_exception_becomes_is_error_without_crashing`, `test_notification_gets_no_reply`, `test_malformed_line_gets_parse_error_and_loop_continues`, `test_line_over_1mb_is_rejected_and_loop_continues`.
- [ ] **Step 2: Run** `python3 -m unittest connector.tests.test_server` from the project root. Expected: FAIL with "No module named board_graph_mcp.server".
- [ ] **Step 3: Implement** `handle` for `initialize` (protocol `2024-11-05`, `serverInfo.name` `board-graph`), `tools/list` (write tools get "Changes your mailbox." appended to the description), `tools/call`, `ping`, and `notifications/*` (no reply). `run` reads one line at a time and writes one line per reply.
- [ ] **Step 4: Run the tests.** Expected: PASS.
- [ ] **Step 5: Commit** `git add connector && git commit -m "feat(connector): stdio JSON-RPC loop and tool table" -- connector`.

### Task 2: Store, config and Graph client

**Files:**
- Create: `connector/board_graph_mcp/store.py`, `connector/board_graph_mcp/graph.py`
- Test: `connector/tests/test_store.py`, `connector/tests/test_graph.py`, `connector/tests/fake_graph.py`

**Interfaces:**
- Produces: `store.home() -> Path`, `store.load(name, default)`, `store.save(name, data, private=False)`. `graph.Graph(base_url: str, get_token: callable)` with `request(method, path, body=None) -> dict` and `class GraphError(Exception)` carrying `status` and `message`. `fake_graph.start() -> (server, base_url, calls)` serves canned Graph answers and records each call.

- [ ] **Step 1: Write the failing tests:** `test_home_uses_board_home_env`, `test_save_is_atomic_and_leaves_no_tmp_file`, `test_private_file_has_mode_600`, `test_load_returns_default_for_missing_or_corrupt_file`, `test_request_sends_bearer_token_and_json_body`, `test_request_url_quotes_ids`, `test_http_error_raises_grapherror_with_status`, `test_token_never_appears_in_error_text`.
- [ ] **Step 2: Run them.** Expected: FAIL (modules missing).
- [ ] **Step 3: Implement** `store` with the same write-temp-then-`os.replace` pattern as the board's atomic writer, and `Graph.request` with `urllib.request`, a 30 second timeout and error text that omits headers.
- [ ] **Step 4: Run the tests.** Expected: PASS.
- [ ] **Step 5: Commit** `feat(connector): store, config and Graph client`.

### Task 3: Device code sign-in and token refresh

**Files:**
- Create: `connector/board_graph_mcp/auth.py`
- Test: `connector/tests/test_auth.py`

**Interfaces:**
- Consumes: `store.load`, `store.save`, `fake_graph` extended with `/devicecode` and `/token` endpoints.
- Produces: `start_device_flow(cfg, post) -> dict` (user_code, verification_uri, device_code, interval, expires_in), `poll_device_flow(cfg, device_code, post) -> dict | None` (None while pending), `access_token(cfg, post=...) -> str` (refreshes when under 120 seconds remain, raises `SignInNeeded`).

- [ ] **Step 1: Write the failing tests:** `test_start_returns_code_and_url`, `test_poll_pending_returns_none`, `test_poll_success_saves_private_token_file`, `test_access_token_uses_cached_token_when_fresh`, `test_access_token_refreshes_when_near_expiry`, `test_revoked_refresh_token_raises_signinneeded`, `test_missing_config_raises_with_setup_hint`.
- [ ] **Step 2: Run them.** Expected: FAIL.
- [ ] **Step 3: Implement** against `https://login.microsoftonline.com/<tenant>/oauth2/v2.0/` with the scopes from config. `post` is injectable so tests run offline.
- [ ] **Step 4: Run the tests.** Expected: PASS.
- [ ] **Step 5: Commit** `feat(connector): device code sign-in and refresh`.

### Task 4: Category and draft tools with the safety rules

**Files:**
- Create: `connector/board_graph_mcp/tools.py`
- Test: `connector/tests/test_tools.py`

**Interfaces:**
- Consumes: `graph.Graph`.
- Produces: `CATEGORY = "Brief: Ignored"`, `set_category(g, message_id) -> dict`, `clear_category(g, message_id) -> dict`, `create_reply_draft(g, message_id, body_html) -> dict` (returns `draftId`, `webLink`), `update_draft(g, draft_id, body_html) -> dict`, and `build_tools(g, cfg) -> dict` for Task 1's table.

- [ ] **Step 1: Write the failing tests:** `test_set_category_adds_when_absent_and_keeps_others`, `test_set_category_twice_does_not_duplicate`, `test_clear_category_removes_only_ours`, `test_ids_with_special_characters_are_quoted`, `test_create_reply_draft_posts_createreply_then_patches_body`, `test_update_draft_refused_when_not_a_draft_and_no_patch_sent`, `test_body_over_200kb_refused`, `test_write_tools_are_flagged_write`.
- [ ] **Step 2: Run them.** Expected: FAIL.
- [ ] **Step 3: Implement** with Graph paths `GET/PATCH /me/messages/{id}` for categories, `POST /me/messages/{id}/createReply` then `PATCH` the new draft, and `GET /me/messages/{id}?$select=isDraft` before any update. The category is not a parameter.
- [ ] **Step 4: Run the tests.** Expected: PASS.
- [ ] **Step 5: Commit** `feat(connector): category and draft tools`.

### Task 5: Sign-in tools, whoami and gated send

**Files:**
- Modify: `connector/board_graph_mcp/tools.py`
- Test: `connector/tests/test_tools_send.py`

**Interfaces:**
- Produces: `whoami(g) -> dict` (address only), `send_to_self(g, cfg, subject, body_html) -> dict`, plus the tool entries `brief_whoami`, `brief_sign_in`, `brief_sign_in_check`, `brief_send_to_self`.

- [ ] **Step 1: Write the failing tests:** `test_send_refused_when_allowsend_false`, `test_send_goes_only_to_signed_in_address`, `test_send_has_no_recipient_parameter`, `test_whoami_returns_address_and_no_token`, `test_sign_in_tools_return_code_and_url_text`, `test_expired_token_gives_sign_in_again_message_and_server_keeps_running`.
- [ ] **Step 2: Run them.** Expected: FAIL.
- [ ] **Step 3: Implement** `POST /me/sendMail` with the recipient taken from `GET /me`, never from the arguments. Save to sent items off.
- [ ] **Step 4: Run all connector tests.** Expected: PASS.
- [ ] **Step 5: Commit** `feat(connector): sign-in tools, whoami and gated send`.

### Task 6: Entry point, setup guide and skill wiring

**Files:**
- Create: `connector/board_graph_mcp/__main__.py`, `connector/README.md`
- Modify: `claude-skills/ignore-actions/SKILL.md`, `claude-skills/brief-ui/SKILL.md`, `claude-skills/pilot/admin-steps.md`, `claude-skills/build_zips.py`
- Test: `connector/tests/test_entry.py`, `claude-skills/tests/test_no_glean_names.py`

**Interfaces:**
- Consumes: everything above. Produces: `python3 -m board_graph_mcp` starting the loop, and skill text that names the tools `brief_set_category`, `brief_clear_category`, `brief_create_reply_draft`, `brief_update_draft`, `brief_send_to_self`.

- [ ] **Step 1: Write the failing tests:** `test_entry_point_answers_initialize_over_a_real_pipe`, `test_skill_text_names_each_write_tool_and_says_to_ask_first`, `test_zips_do_not_ship_token_or_config_files`.
- [ ] **Step 2: Run them.** Expected: FAIL.
- [ ] **Step 3: Implement** the entry point and the text. The README gives the Entra app registration steps (public client, device code allowed, the four scopes, copy the tenant id and client id into `graph-config.json`) and the one command `claude mcp add --scope user board-graph -- python3 <path>/connector/board_graph_mcp/__main__.py`. The skills say that write tools are used only after the reader says "apply", and that each call is approved by the reader.
- [ ] **Step 4: Run every suite:** `connector`, `brief-ui`, `triage-board`, `ignore-actions`, and `claude-skills/tests`. Expected: all PASS.
- [ ] **Step 5: Commit** `feat(connector): entry point, setup guide, skill wiring`.

### Task 7: Live proof on one real message (manual, needs the Entra app)

**Files:**
- Modify: `claude-skills/spike/spike-results.md`

- [ ] **Step 1:** The reader registers the Entra app and fills `graph-config.json`. Run `claude mcp add` from the README.
- [ ] **Step 2:** In Claude Code call `brief_sign_in`, open the URL, enter the code, then `brief_sign_in_check`. Expected: `brief_whoami` returns the reader's address.
- [ ] **Step 3:** Take one message id from a real search through the official connector. Call `brief_set_category` on it. Expected: the category shows in Outlook on that message. If Graph answers 404, the ids differ: record it, and add an id conversion task before anything else.
- [ ] **Step 4:** Call `brief_clear_category` on the same message. Expected: the category is gone and other categories are untouched.
- [ ] **Step 5:** Create a reply draft on a test mail, update its body, and confirm in Outlook. Do not send. Record the results as probes P2 and P4 in the spike notes and commit.
