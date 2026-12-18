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
| Data room access | Partly in place | Target room is on Perimeter's Ideals corporate account. API add-on status to confirm with account manager. |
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
- Add one note per data room when access arrives: platform, login type, MFA, download method, owner.

## Rules

- Never store credentials in this folder, in code, or in tickets.
- Log each access request and decision here with the date.
