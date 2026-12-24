# Ideals public API: endpoint reference

Source: https://gateway.idealsvdr.com/api-docs (Scalar viewer) loads https://gateway.idealsvdr.com/swagger/v1/swagger.json. Title "Ideals public endpoints", version v1. Crawled 2026-12-18 from the browser, because direct HTTP requests to the site return 202 with an empty body.

## Auth

```mermaid
flowchart LR
    C[Our sync job] -->|API key in Authorization header| E[Public endpoints]
    C -->|OAuth2 authorization code| T[Token at gateway.idealsvdr.com/mcp/token]
    T -->|access token with scopes| E
```

- **ApiKey:** header `Authorization`. Created per user in the corporate account (API, then Keys).
- **OAuth2:** authorization URL `https://auth.idealsvdr.com/connect/authorize`, token URL `https://gateway.idealsvdr.com/mcp/token`. Scopes include `documents.read`, `documents.write`, `rooms.read`, `users.read`, `qna.read`, `reports.read`, `offline_access`, and `integrations_api` (required for all public endpoints under OAuth).
- **Bearer:** raw JWT from OAuth2, for integration endpoints.

## Endpoints relevant to the sync (Documents tag)

| Method | Path | Use in our plan |
|---|---|---|
| GET | `/api/v1/projects` | List rooms (`list_rooms`) |
| GET | `/api/v1/projects/{projectId}/documents?folderId=` | List folder contents (`list_files`) |
| GET | `/api/v1/projects/{projectId}/documents/{documentId}/download` | Fetch file bytes (`fetch`) |
| POST | `/api/v1/projects/{projectId}/documents/upload` | Upload into room (not needed for sync) |
| GET | `/api/v1/projects/{projectId}/documents/recycle-bin` | Find deleted files (flag `removed`) |
| POST | `/api/v1/projects/{projectId}/documents/search` | Search by name, optional |
| POST | `/api/v1/projects/{projectId}/documents/semantic-search` | Semantic search, optional |
| POST | `/api/v1/projects/{projectId}/documents/{documentId}/summary` | AI summary, optional |
| GET | `/api/v1/projects/{projectId}/folders/{folderId}/permissions` | Folder permissions, for audit |
| GET | `/api/v1/projects/{projectId}/documents/{documentId}/permissions` | Document permissions, for audit |
| POST | `/api/v1/projects/{projectId}/reports/project-index/export` | Full document index export, possible bulk list |
| POST | `/api/v1/projects/{projectId}/reports/activity-logs` | Activity log, possible change feed |
| GET | `/api/v1/projects/{projectId}/users` | Participant list, for access audit |

Other tags (not needed for sync): corporate accounts, labels, link templates, Q&A, terms of access, project attributes, groups, project closure.

## Document object (fields available)

From `DocumentFile` and `DocumentFolder` schemas:

| Field | Type | Use |
|---|---|---|
| `id` | uuid | Stable file ID (`file_id`) |
| `name` | string | File name |
| `parentId`, `parentName`, `parentIndex`, `index` | uuid, string | Folder path and order |
| `createdAt` | date-time | Upload time |
| `size` | int64 | Byte size (`size`) |
| `versionNumber` | int32 | Version number (`revision`) |
| `versionCorrelationId` | uuid | Groups versions of one document |
| `isLastVersion` | bool | Only the latest version is the current one |
| `fileExtensionType`, `isBinary`, `pagesCount` | string, bool, int | Type routing for diff |
| `publicationStatus`, `redactionStatus` | enum | Unpublished files should not sync |
| `dataType` | string | File or folder |

**Not provided:** a modified timestamp, a content hash (SHA-256 or MD5). Plan impact below.

## Impact on the sync plan

- **`modified`:** use `createdAt` of the latest version. Treat the version number as the change signal.
- **`revision`:** use `versionNumber`. A higher number means changed content. This avoids a download to check.
- **`sha256`:** still needs a download and hash, because the API gives no checksum. Use only when `versionNumber` is unchanged and size changed (rare case) or to verify a copy.
- **`prev_sha256`:** keep the previous copy in the versions folder, as planned. Ideals keeps old versions, but download of older versions is not confirmed by the spec. Check `versionCorrelationId` in the list response to find them.
- **`removed`:** compare the listing to the manifest. Use the recycle-bin endpoint to confirm a file was deleted rather than moved.
- **`publicationStatus`:** skip unpublished files, since they are not yet visible to counterparties.
- **Folder-level check:** `filesCount` and `filesSize` on folders give a cheap pre-check before listing a folder. Not confirmed as current in real time.

## Open questions

- Does the list response include only the latest version, or all versions? (`isLastVersion` suggests both.)
- How does a new version appear in the API (same `id` with higher `versionNumber`, or a new `id`)?
- Does the download endpoint accept a version ID for an older version?
- Rate limits and pagination on the list endpoint (not in the spec excerpt checked).
- Does the API key see unpublished files, or only published ones?
