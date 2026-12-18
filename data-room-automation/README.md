# Data room automation: task files tracker

Holds every file needed across the whole task: download data room documents into SharePoint for Glean, with scheduled refresh.

## Status

| Item | Status | Notes |
|------|--------|-------|
| Azure DevOps ticket | Drafted, not created | Text in chat. No ADO connector here. |
| Data room access | Pending | George arranging access per room. |
| Credentials | Pending | Shared by user after access granted. Store in secure vault only. |
| Data room platform and login flow | Unknown | Confirm once access exists. |
| Seller terms on automated download | Unknown | Legal check per seller. |
| SharePoint target site and permissions | Unknown | Needed so Glean can read folders. |
| Refresh frequency | Unknown | Propose daily, to agree. |

## Folder layout

- `README.md`: this tracker.
- Add one note per data room when access arrives: platform, login type, MFA, download method, owner.

## Rules

- Never store credentials in this folder, in code, or in tickets.
- Log each access request and decision here with the date.
