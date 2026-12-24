# Ideals Platform menu: crawl findings

Source: header menu "Platform" on https://www.idealsvdr.com/. Crawled 2026-12-18. Marketing pages. Each page text was cut at about 2,500 characters, so FAQ answers may be partly missing. The MCP and AI pages are covered in [mcp.md](mcp.md) and the AI page text was captured earlier.

## Pages in the menu (16)

```mermaid
flowchart TD
    P[Platform menu] --> G1[Deal prep]
    P --> G2[Files and documents]
    P --> G3[Deal workflow]
    P --> G4[Access and security]
    P --> G5[Insight and control]
    P --> G6[AI and integrations]
    G1 --> A1[Staging Hub]
    G1 --> A2[Project settings]
    G1 --> A3[Multi-project management]
    G1 --> A4[Project archiving]
    G2 --> B1[Document management]
    G2 --> B2[External file sharing]
    G3 --> C1[DD checklist]
    G3 --> C2[Questions and answers]
    G3 --> C3[Electronic signature]
    G4 --> D1[Users and permissions]
    G4 --> D2[Industry-leading security]
    G5 --> E1[Reports and insights]
    G6 --> F1[Artificial intelligence]
    G6 --> F2[Ideals MCP]
    G6 --> F3[Integrations]
    G6 --> F4[API]
```

## Findings by page

| Page | Key points |
|---|---|
| [Staging Hub](https://www.idealsvdr.com/ideals-staging-hub/) | Pre-deal space for sell side. Bulk upload, folder hierarchy, SharePoint integration for bulk updates. One-click migration of folder structure to the data room. |
| [Project settings](https://www.idealsvdr.com/project-settings/) | Branding, watermarks, terms of use per group, project statuses (live, lock, close, archive). Security: two-factor authentication, IP restrictions, email domain restriction, email verification. |
| [Document management](https://www.idealsvdr.com/document-management/) | Bulk upload and transfer. Sources include desktop, USB, SharePoint, OneDrive. Desktop app syncs one-way or bidirectional every 3 minutes. Full version history: new versions do not overwrite old ones. New uploads unpublished by default. Only admins publish. |
| [Users and permissions](https://www.idealsvdr.com/users-and-permissions-management/) | 8 permission levels. Hide documents per user. Scheduled access dates. Two-factor authentication. IP, email, and domain login restrictions. Activity log per user. |
| [Due diligence checklist](https://www.idealsvdr.com/dd-checklist/) | Excel-style checklists (XLSX upload). Live collaboration. Checklist files do not count against storage. Full audit log. |
| [Questions and answers](https://www.idealsvdr.com/streamlined-qa/) | Question routing, approvals, FAQ, bulk import from Excel, email alerts. |
| [Electronic signature](https://www.idealsvdr.com/e-signature/) | Signing inside the room. Only admins send requests. PDF, DOC, DOCX, RTF, TXT accepted. eIDAS, ESIGN, UETA. Signed files do not count against storage. |
| [External file sharing](https://www.idealsvdr.com/external-links/) | Share selected files outside the room without an account. Expiry dates, watermarks, download control, email or domain limits. Only PDF-convertible and Excel files. |
| [Reports and insights](https://www.idealsvdr.com/reports-and-analytics/) | Dashboard, activity log, engagement matrix, document views, data storage report, scheduled report emails. |
| [Multi-project management](https://www.idealsvdr.com/multi-project-management/) | Central hub for many projects. Templates, attributes, bulk user management, session timeout, password policy. |
| [Project archiving](https://www.idealsvdr.com/project-archiving/) | Read-only immutable archive. Password-protected ZIP download. USB archive shipped in 2 business days. |
| [Industry-leading security](https://www.idealsvdr.com/virtual-data-room-security/) | SecurityScorecard 99/100 and UpGuard 948/950 (vendor-reported). ISO 27001, 27017, 27018, 27701, 42001. SOC 2 and SOC 3. GDPR. HIPAA. Data residency options. |
| [Artificial intelligence](https://www.idealsvdr.com/artificial-intelligence-at-ideals/) | AI redaction, translation, search. ISO 42001. Covered in [ai.md](ai.md). |
| [Ideals MCP](https://www.idealsvdr.com/mcp/) | AI-tool connector. Covered in [mcp.md](mcp.md). |
| [Integrations](https://www.idealsvdr.com/integrations/) | Lists AI agents (MCP, Claude, ChatGPT, Copilot, others), due diligence tools, n8n, Zapier, SharePoint, OneDrive, Google Drive (coming soon), Dropbox (coming soon). |
| [API](https://www.idealsvdr.com/api-integrations/) | Enterprise add-on. Keys per user with expiry, revocable, fully audited. Bulk upload and download to projects and external storage. Endpoint docs stated at gateway.idealsvdr.com/api-docs. Admins delete keys. |

## Relevant to the sync plan

- **API endpoint docs are public.** The help center said the reference was not public. This page points to `gateway.idealsvdr.com/api-docs`. Not crawled yet. Next step: crawl that page to confirm file list, modified time, and revision fields.
- **Version history.** Ideals keeps old versions when a file is re-uploaded. This may give us a `revision` value for change detection. Confirm through the API.
- **Two-factor authentication and IP restrictions.** Both can block an automated login. Ask the room admin for an API-only route or an allowlist for our agent's IP.
- **Desktop sync.** Ideals has its own one-way sync client. It is a user tool, not a server job. Not a fit for the Glean agent.
- **SharePoint import.** Ideals can import from SharePoint. That is the reverse of our flow (we push from Ideals to SharePoint). It does not change our design.
- **Storage.** Checklists and signed files do not count against storage. Rooms have a storage limit, which may matter for large downloads.

## Open questions

- Does the API expose revision history for files, or only the current version?
- Can the API key read rooms without 2FA, and can 2FA be scoped to user logins only?
- Is there an IP allowlist option for API keys?
- Which features are part of our current subscription (the API page says Enterprise add-on only)?
