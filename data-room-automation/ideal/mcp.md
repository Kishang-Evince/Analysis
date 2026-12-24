# Ideals MCP: findings

Source: [Ideals MCP page](https://www.idealsvdr.com/mcp/#how-it-works). Crawled 2026-12-18. Marketing page, not technical docs.

## What it is

The Ideals Model Context Protocol (MCP) server links AI tools (Claude, Copilot, ChatGPT) to a project. The AI acts inside the data room on the user's behalf: set up folders, review documents, process Q&A, track activity.

```mermaid
flowchart LR
    U[User in AI tool<br/>Claude, Copilot, ChatGPT] -->|prompt| M[Ideals MCP server]
    M -->|acts within user permissions| R[Ideals data room]
    R -->|every action| A[Audit trail]
```

## Setup (3 steps, per page)

1. Admin enables the AI tool in Settings > Integrations for user groups.
2. User adds Ideals as a connector in the AI tool. Existing access rights carry over.
3. User prompts in plain language.

## Claims on the page

- Actions stay within existing permissions.
- Every action is captured in a full audit trail.
- Data is not used to train AI models.
- Page lists a "Start free trial" option.

## Not on the page

- Endpoints, auth method (API key, OAuth, SSO), and MFA handling.
- Bulk file download or scheduled sync.
- Whether MCP access is included in the Enterprise API add-on.
- FAQ answers (collapsed on the page, not captured).

## Impact on the sync plan

- MCP is a conversational interface for an AI tool. It is not a bulk file-sync API.
- It does not replace the REST API adapter for scheduled downloads in [PLAN.md](../PLAN.md).
- It may still be useful for ad hoc checks (for example, "list new files in room X") if its access model is confirmed.

## Open questions

- Is MCP included in our Enterprise API add-on, or a separate purchase?
- Which AI tools are approved for use on our rooms?
- Does an MCP connector run under a named user? If so, that user's permissions limit what the agent can read.
- Can the MCP server list files and their modified times? If yes, it may help change detection.
