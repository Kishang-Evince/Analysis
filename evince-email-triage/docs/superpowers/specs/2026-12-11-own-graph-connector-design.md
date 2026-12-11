# Own Graph connector for the board's write actions

Status: draft. The user opted out of questions, so every call below is mine and is listed for correction at the end. Builds on `2026-12-11-ignore-persistence-and-outlook-category-design.md`.

## Intent

The official Microsoft 365 connector reads mail well but offers no write tools, and getting them depends on an Entra admin and a Claude owner. We build a connector of our own with a few narrow write tools. It lets the board mirror Ignore in Outlook, create and rewrite reply drafts, and optionally mail the brief to the reader. Reads stay on the official connector.

## Goals

- Write tools for exactly these actions: add or remove the "Brief: Ignored" category on one message, create a reply draft, update that draft's body, and send the brief to the signed-in user.
- Runs on the reader's own computer, started by Claude Code. Nothing is hosted.
- The reader signs in once in the browser. The token stays on their computer.
- Every write tool asks for approval in Claude Code each time.
- VIPs, topics, writing style and the ignored list stay in plain JSON files under `~/.claude/outlook-action-board/`, read and written by scripts. No Microsoft permission is involved.

## Non-goals

- No read tools. No hosting. No cloud or claude.ai use. No shared team token.
- No delete, move, forward or send-to-others.

## Anti-goals

- A tool that can send mail to anyone but the signed-in user.
- A write that Claude Code runs without asking.
- A token or a mail body in a log or in the chat.

## Constraints

- Python 3.14 standard library only. The machine has no `mcp` or `msal` package.
- Protocol: MCP over standard input and output, JSON-RPC 2.0, one JSON message per line.
- Microsoft Graph v1.0 over `urllib`.
- Needs our own Entra app registration, a public client with device code sign-in. Delegated scopes: `offline_access`, `User.Read`, `Mail.ReadWrite`, and `Mail.Send` only if sending is switched on.
- Whether the reader can consent to Mail.ReadWrite alone, or needs an admin, depends on the tenant and is unverified.

## Approaches

1. **Local stdio server, device code sign-in (chosen).** One file set, no hosting, works in Claude Code today. Per computer.
2. **Hosted remote connector.** Works in claude.ai and for teams, but needs hosting, a public address, token storage for every user and a security review. Too heavy for now.
3. **Power Automate flows as tools.** No code, but ties us to a flow platform and its limits, and the flow runs under a connection owner. Rejected for control.

## Design

**Layout.** `connector/board_graph_mcp/` holds `server.py` (protocol loop), `tools.py` (tool table and the safety rules), `graph.py` (Graph client), `auth.py` (device code sign-in and refresh) and `store.py` (the files under the home folder). Tests live in `connector/tests/` and use a fake Graph on a local port.

**Tools.** `brief_whoami`, `brief_sign_in`, `brief_sign_in_check`, `brief_set_category`, `brief_clear_category`, `brief_create_reply_draft`, `brief_update_draft`, `brief_send_to_self`. The write tools carry a write flag in their description so Claude Code treats them as changing data.

**Safety rules, enforced in the server and not only in the skill.**
- The category is the constant `Brief: Ignored`. Other category names are refused.
- A draft is only created as a reply to an existing message. Update is refused unless Graph says the message is a draft.
- Send goes only to the signed-in address, and only when `graph-config.json` has `allowSend: true`.
- Other categories on a message are kept. The ignore category is never added twice.

**Setup.** The reader or an admin registers the Entra app and writes `tenantId` and `clientId` into `graph-config.json`. Then `claude mcp add --scope user board-graph -- python3 <path>/server.py`.

**Use by the skills.** After the reader says "apply", the ignore skill calls `brief_set_category` for each newest message of an ignored thread, one approval each. Undo calls `brief_clear_category`. The draft skill calls the draft tools.

## Left to the builder

- Exact Graph paths and the shape of error text.
- Token cache layout beyond "owner-only file".
- The wording shown to the reader during sign-in.

## Risks and the first proof

- The message ids from the official connector may not work as Graph ids. A live probe settles it before any skill change.
- The tenant may require an admin for Mail.ReadWrite. Then the admin step is smaller but not gone.
- The category may show without a colour because it is not in the master list. Acceptable.

## My calls, for the user to correct

- Stay local and stdio, not hosted.
- Keep reads on the official connector.
- Send is off by default.
- Sign in by device code, not a browser redirect, because it needs no local web server.
