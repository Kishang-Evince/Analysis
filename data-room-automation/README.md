# Data room automation: task files tracker

Holds every file needed across the whole task: download data room documents into SharePoint for Glean, with scheduled refresh.

## Task flow

```mermaid
flowchart LR
    A[Azure DevOps ticket<br/>drafted] --> B[Data room access<br/>partly in place]
    B --> C[Credentials<br/>pending]
    C --> D[Build sync job<br/>and SharePoint library]
    D --> E[Glean agent schedule]
    E --> F[Live refresh<br/>and run log]
```

## Status

| Item | Status | Notes |
|------|--------|-------|
| Azure DevOps ticket | Drafted, not created | Text in chat. No ADO connector here. |
| Data room access | Blocked on API | Target room is on Perimeter's Ideals corporate account, but the API add-on is not enabled. Request it from the Ideals account manager. |
| Desktop sync (fallback) | Requirements checked | Windows 10 or 11 PC, always on, .NET Framework 3.5+. Sign-in needs project access and 2FA code if enabled. Sync folder must be local: not SharePoint or OneDrive synced, not a network share. Glean and Ideals help center, no internal notes. |
| Credentials | Pending | API key from the Ideals corporate account, owner to name. Store in secure vault only. |
| Data room platform and login flow | Partly known | Ideals API route applies to our account. Seller-login-only rooms still unverified. |
| Seller terms on automated download | Unknown | Legal check per seller. |
| SharePoint target site and permissions | Unknown | Needed so Glean can read folders. |
| Refresh frequency | Unknown | Propose daily, to agree. |

## Folder layout

```mermaid
flowchart TD
    F[data-room-automation/] --> R[README.md<br/>this tracker]
    F --> P[PLAN.md<br/>user story, architecture, steps]
```

- `README.md`: this tracker.
- `PLAN.md`: user story and Glean agent plan.
- `ideal/mcp.md`: Ideals MCP findings (AI-tool connector, not a sync API).
- `ideal/platform-pages.md`: crawl of the 16 pages under the Platform menu.
- `ideal/ai.md`: Ideals AI features (redaction, translation, search).
- `ideal/api-spec.md`: Ideals public API endpoints, auth, and document fields (from the OpenAPI spec).
- `ideal/platform-full-text.md`: full text of the 16 Platform menu pages.
- `RESEARCH.md`: every option analysed, with roadmap and blockers (internal).
- `CLIENT-RESEARCH.md`: client-facing research summary with options, recommendation, and actions needed.
- `WINDOWS-PLAN.md`: plan to run the sync on the Windows production server, with the setup file design and the proof steps.
- `WINDOWS-SETUP-GUIDE.md`: step by step guide to set up and operate the sync on the Windows server.
- `BEFORE-PRODUCTION.md`: checklist of hardening work to finish after the MVP and before the daily schedule goes live.
- `GLEAN-FEATURES.md`: who uses the Glean agent, the questions they ask, and the feature list by priority.
- `GLEAN-AGENT-PLAN.md`: staged plan to build the agent with the P1 and P2 features for finding files, changes, and gaps.
- `GLEAN-AGENT-INSTRUCTIONS.md`: the text of the Data Room Assistant agent in Glean.
- `GLEAN-ACCESS-FIX.md`: why Glean shows "No access" on the SharePoint test files, and the admin steps to resolve it.
- Add one note per data room when access arrives: platform, login type, MFA, download method, owner.

## Rules

- Never store credentials in this folder, in code, or in tickets.
- Log each access request and decision here with the date.
