# Research: getting data room files into SharePoint for Glean

Status as of 2026-12-18. Goal: copy files from seller data rooms (Ideals first) into SharePoint, refreshed on a schedule, so Glean can search them.

## Summary

| # | Option | Automated | Status | Main blocker |
|---|---|---|---|---|
| 1 | Ideals REST API | Yes | Blocked | API add-on not enabled |
| 2 | Ideals MCP connector | No | Not a fit | Chat tool, not a bulk sync |
| 3 | Ideals desktop sync | Yes, on a PC | Unconfirmed | Licence unknown, local folder only, 2FA |
| 4 | Manual download, or project archive ZIP | No | Available | Per-file approval, room invite, archive needs room admin, snapshot only |
| 5 | Browser crawl with login | Yes | Ruled out | Credentials, 2FA, terms, bot blocking |
| 6 | Attended click script for room ZIP | Partly (user present) | Untested | Needs download rights, not unattended, no change detection |

## 1. Ideals REST API

- **Finding:** Enterprise add-on. Endpoint reference is public: 57 endpoints. Auth is an API key or OAuth2. File records have no modified time and no hash, only `size` and `versionNumber`.
- **Plan:** Ask the account manager to enable the add-on. Admin creates a key. Build the adapter.
- **Blocker:** API add-on not enabled. Our participant login shows no API menu. The account's role is "user", and the API page says only corporate account owners and managers can get keys, so this account cannot create one even after the add-on is enabled.
- **Sources:** [Ideals API help](https://helpcenter.idealsvdr.com/en/articles/11631912-api), [Ideals API page](https://www.idealsvdr.com/api-integrations/), [Ideals API spec](https://gateway.idealsvdr.com/swagger/v1/swagger.json), [api-spec.md](ideal/api-spec.md), [sign-in check on the Ideals app](https://app.idealsvdr.com/projects/all).

## 2. Ideals MCP connector

- **Finding:** AI tools (Claude, ChatGPT, Copilot) work inside a room through a connector, within the user's permissions.
- **Plan:** None for sync. Ad hoc use only.
- **Blocker:** Conversational, no scheduled bulk download. Data goes to a third-party AI tool.
- **Sources:** [Ideals MCP page](https://www.idealsvdr.com/mcp/), [mcp.md](ideal/mcp.md).

## 3. Ideals desktop sync

- **Finding:** Windows 10 or 11 only, .NET 3.5+. Syncs a room folder to a local folder, one-way or two-way. Room changes arrive about every 3 minutes. Sign-in needs 2FA code if enabled. Local folder must not be cloud-synced or a network share.
- **Plan:** Confirm licence. Run a Windows PC with a service user. Sync to a local folder. Copy that folder to SharePoint with a job (not built).
- **Blockers:** Licence unknown. 2FA blocks unattended sign-in. Cannot sit under a SharePoint sync client, so needs a copy step.
- **Sources:** [Ideals sync help](https://helpcenter.idealsvdr.com/en/articles/7733504), [Ideals downloading with desktop app](https://helpcenter.idealsvdr.com/en/articles/7733505-downloading-files-using-ideals-vdr-desktop), [Ideals sync issues](https://helpcenter.idealsvdr.com/en/articles/10116332-synchronization-issues-checklist), [Glean chat answer](https://app.glean.com/chat/562b3f14fe0840ff887630391e80dab9), checked against the help center.

## 4. Manual download, or project archive ZIP

- **Finding:** Participants download in the browser. Our rules need approval per file.
- **Plan:** Room admin invites our user with download rights. User downloads approved files. Upload to SharePoint.
- **Blockers:** Per-file approval, slow for large rooms. Manual each refresh, no change detection. Seller terms must allow download.
- **Sources:** [Ideals app](https://app.idealsvdr.com/projects/all) (participant access, Project Prosper). Per-file approval is an internal rule, not a web source.

### Variant of option 4: project archive ZIP

- **Finding:** Room admin creates an archive and downloads it as a password-protected ZIP. Also a USB drive, shipped in 2 business days.
- **Plan:** Admin creates the archive. Admin sends ZIP and password securely. Unzip and upload.
- **Blockers:** Needs room admin. Snapshot only, no refresh. Password transfer must be secure.
- **Sources:** [Ideals project archiving](https://www.idealsvdr.com/project-archiving/).

## 5. Browser crawl with login (Playwright)

- **Finding:** Non-browser requests to the Ideals site return HTTP 202 with an empty body. Browser-based fetch works for public pages only.
- **Plan:** None. Ruled out.
- **Blockers:** Would need stored credentials or session. 2FA blocks unattended login. Ideals terms (revised 2026-11-11) do not name crawling or scraping, but Ideals may suspend access for automated use that is "unusual, excessive or disproportionate". Seller terms unknown. Source: [Ideals terms](https://www.idealsvdr.com/terms-and-conditions-of-services/). Getting past bot blocking is not allowed.
- **Attribution:** the Ideals room app sends Sentry traces tagged with the signed-in user's id, name, and email. IP and user agent are not recorded. Crawling under our login would be traceable to that user. Source: Sentry payload pasted by user, 2026-12-18 (room app, release 1.1.8328).
- **Sources:** [Ideals MCP page](https://www.idealsvdr.com/mcp/) (direct request returned 202, 0 bytes), [Ideals security](https://www.idealsvdr.com/virtual-data-room-security/) (2FA and bot-related controls).

## 6. Attended click script for a room ZIP

- **Finding:** A user-run script clicks the room's Download button in the user's own signed-in browser and saves the ZIP. It is one action per run, not a page-by-page crawl. The user signs in and enters the 2FA code, so no credentials are stored or shared. The app shows a Download button on the Documents page.
- **Plan:** User signs in. Script clicks Download by element name (not pixel position, which breaks when the layout shifts) and saves the ZIP. A second step unzips and uploads to SharePoint. Test once first to see what the button produces.
- **Blockers:** Not unattended, because 2FA and the session need the user present, so no scheduled run. Downloads the whole room each time, so change detection must be done after unzipping. Needs download rights for role "user", untested. ZIP size limits unknown. Seller terms must allow download. Each run is traceable to the user account.
- **Sources:** [Ideals terms](https://www.idealsvdr.com/terms-and-conditions-of-services/) (no ban on this, suspension only for unusual or excessive automated use), [Ideals app](https://app.idealsvdr.com/projects/all) (Download button seen on the Documents page).

## Why we are blocked: account role

Our Ideals login has role "user" in the room (confirmed by the user from the room's participant data, 2026-12-18). That role cannot reach the admin areas that options 1, 2, and 3 depend on.

```mermaid
flowchart TD
    R[Our login: role user] --> A[API keys]
    R --> M[MCP connector]
    R --> D[Desktop sync]
    A -->|needs corporate owner or manager| XA[No access]
    M -->|admin enables AI tool in Settings, Integrations| XM[No access]
    D -->|app download offered, sync use and licence unconfirmed| QD[Unverified]
```

| Option | What it needs | What we saw with this login | Verified |
|---|---|---|---|
| 1 API | API add-on, then key made by a corporate owner or manager | No corporate account or API menu. `/corporate-account` redirects to All projects | Partly: menus absent, add-on state not visible |
| 2 MCP | Admin enables the AI tool in Settings, Integrations | Project settings show only Personal. `/settings/integrations` redirects to Documents | Partly: redirect may also mean the page does not exist |
| 3 Desktop sync | App licensed, project access, 2FA code if on | "Download application" button is shown in the app. Licence and sync permissions not checked | No |

What is confirmed: the role is "user", no admin menus appear, and the Ideals pages say keys and integrations are admin actions. What is not confirmed: that the redirects are permission blocks (a missing page would also redirect), the add-on state, and the desktop licence. Ask the Ideals corporate owner or account manager to confirm.

Sources: [Ideals API help](https://helpcenter.idealsvdr.com/en/articles/11631912-api) (keys in the corporate account), [Ideals API page](https://www.idealsvdr.com/api-integrations/) (owners and managers), [Ideals MCP page](https://www.idealsvdr.com/mcp/) (admin enables in Settings, Integrations), [Ideals app](https://app.idealsvdr.com/projects/all) (our checks).

## Open questions

- Is the desktop app licensed for our account? (3)
- Can 2FA be exempted for a service user? (1, 3)
- Do seller terms allow automated download? (all)
