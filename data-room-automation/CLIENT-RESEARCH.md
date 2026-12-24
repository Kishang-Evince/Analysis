# Data room to SharePoint sync: options researched

Prepared for Perimeter. 2026-12-18.

**Goal:** copy files from seller data rooms (Ideals first) into SharePoint and keep them current, so Glean can search them.

```mermaid
flowchart LR
    R[Ideals data room] -->|option 1 to 6| S[SharePoint]
    S --> G[Glean search]
```

## Options researched

| # | Option | Auto refresh | Result | Blocker | Source |
|---|---|---|---|---|---|
| 1 | Ideals API | Yes | Best long-term | API add-on not enabled. Keys need a corporate owner or manager. Our login role is "user" | [API help](https://helpcenter.idealsvdr.com/en/articles/11631912-api), [API reference](https://gateway.idealsvdr.com/api-docs) |
| 2 | Ideals MCP connector | No | Not suitable | AI chat tool, not a bulk copy | [MCP page](https://www.idealsvdr.com/mcp/) |
| 3 | Ideals desktop sync | Yes, on a Windows PC | To confirm | Licence unknown. 2FA code at sign-in. Folder must be local, so it needs a copy step to SharePoint | [Sync help](https://helpcenter.idealsvdr.com/en/articles/7733504), [Sync issues](https://helpcenter.idealsvdr.com/en/articles/10116332-synchronization-issues-checklist) |
| 4 | Manual download, or project archive ZIP created by a room admin | No | Possible | One-time copy, no refresh. Slow for large rooms. Download rights can be granted. The archive needs a room admin | [Ideals app](https://app.idealsvdr.com/projects/all), [Archiving](https://www.idealsvdr.com/project-archiving/) |
| 5 | Browser crawl with stored login | Yes | Not recommended | Needs stored credentials and 2FA bypass. Ideals can suspend unusual automated use | [Ideals terms](https://www.idealsvdr.com/terms-and-conditions-of-services/) |
| 6 | Attended click script for a room ZIP | Partly | Untested | Perimeter provides a signed-in session. User must be present. Whole room each time. Download rights can be granted | [Ideals terms](https://www.idealsvdr.com/terms-and-conditions-of-services/) |

## Recommendation

Pursue the **API (option 1)** for scheduled refresh. In parallel, check the **desktop app licence (option 3)** as fallback. Use an **download (option 4 or 6)** for an initial copy.

## What we need

1. Ideals account manager: enable the API add-on and confirm the desktop app licence.
2. Perimeter corporate owner or manager: create the API key (our login cannot).
3. Perimeter legal: confirm seller terms allow bulk or automated download.
4. Room admin: grant download rights to our user (Perimeter confirms these can be given) and provide a signed-in session for attended downloads.
