# Plan: Data room to SharePoint sync, orchestrated by Glean agent

Data room: https://www.idealsvdr.com/artificial-intelligence-at-ideals/ (Ideals VDR product page). Access is given per deal room. More data room types will follow, so the design is split into layers.

## Big picture

```mermaid
flowchart LR
    subgraph IN[1. Input layer: source adapters]
        I1[Ideals adapter]
        I2[Future: Datasite adapter]
        I3[Future: Intralinks adapter]
        I4[Future: other source adapter]
    end
    subgraph PR[2. Processing unit: source-neutral]
        N[Normalise to common file record]
        M[(Manifest and run log)]
        Q[Change detection and checks]
    end
    subgraph OUT[3. Output layer: sinks]
        O1[SharePoint writer via Graph]
        O2[Future sink]
    end
    G[Glean agent<br/>schedule and config] --> IN
    I1 --> N
    I2 --> N
    I3 --> N
    I4 --> N
    N --> Q --> M
    Q --> O1
    Q -.-> O2
    O1 --> GS[Glean search]
    V[(Secret store)] -.-> IN
    V -.-> OUT
```

## Layer contracts

Each layer talks to the next through a fixed contract. Adding a data room type must not change the layers below the adapter.

1. Input layer (source adapters). One adapter per data room type. Each adapter implements the same four calls:
   - `list_rooms()`: rooms this account can see.
   - `list_files(room, since)`: files with ID, path, size, and modified time.
   - `fetch(file)`: the file bytes.
   - `health()`: whether login or key still works.
   Adapter-specific details (API key, MFA, login flow, endpoints) stay inside the adapter.
2. Processing unit (source-neutral). Receives only the common file record: `source_type`, `room_id`, `path`, `file_id`, `modified`, `sha256`, `size`. It does not know which data room the file came from. It does:
   - change detection against the manifest (new, changed, removed);
   - hash check so unchanged content is not re-written;
   - run log and failure alerts.
3. Output layer (sinks). Takes processed files and writes them. First sink is SharePoint through Microsoft Graph. A later sink (for example another document store) plugs in the same way.

Glean reads the SharePoint library. It does not talk to the data room or to the adapters.

## Configuration (no secrets in it)

Each data room is one entry in a config file kept outside code. Example shape only:

```yaml
rooms:
  - name: ideals-target-a
    adapter: ideals          # picks the adapter
    room_id: <Ideals project id>
    secret_ref: vault://ideals-api-key   # reference only, never the value
    sink: sharepoint
    sink_target: DealA/Data Room
    schedule: daily
```

Adding a room means adding an entry. Adding a source type means adding one adapter module that meets the contract above.

## User story (draft)

As a Perimeter deal team member,
I want new and changed documents in any seller data room copied automatically into the matching SharePoint folder,
so that Glean can search and answer questions about contracts and blueprints without anyone downloading files by hand.

Acceptance criteria:

1. Each data room maps to one SharePoint folder, with the room's folder structure kept.
2. The first run copies every document in the room.
3. A scheduled run (proposed daily) adds new files and replaces changed files.
4. Files removed from the room are flagged in the run log and kept in SharePoint.
5. Each run writes a log: date, room, source type, added, updated, flagged, errors.
6. The owner gets an alert when login or the API key fails.
7. A new data room type is added by writing one adapter. Processing and SharePoint output do not change.
8. No credential appears in code, config, tickets, chat, or Glean prompts.

```mermaid
flowchart TD
    A[Scheduled run starts] --> B[For each room in config]
    B --> C[Adapter health check]
    C -->|fail| Z[Alert owner, skip room]
    C -->|ok| D[Adapter list_files since last run]
    D --> E{Compare to manifest}
    E -->|new| F[Fetch and write to sink]
    E -->|changed| G[Replace sink copy]
    E -->|unchanged| H[Skip]
    E -->|removed| J[Flag in run log, keep copy]
    F --> K[Update manifest and run log]
    G --> K
    H --> K
    J --> K
    K --> L{Any error?}
    L -->|yes| Z
    L -->|no| M[Done until next run]
```

## What the sources say

- Ideals has a public API. It is an Enterprise add-on, enabled by the account manager. ([Ideals Help Center: API](https://helpcenter.idealsvdr.com/en/articles/11631912-api))
- The API supports uploading and downloading files to and from external platforms such as SharePoint. The endpoint reference is public at gateway.idealsvdr.com/api-docs (Scalar viewer, OpenAPI at /swagger/v1/swagger.json). It has 57 endpoints. File list, download, and version fields are in [ideal/api-spec.md](ideal/api-spec.md). The spec has no modified time or content hash, so change detection uses `versionNumber` and `size`.
- Auth is an API key created in the corporate account (API, then Keys). The key is shown once. It is tied to one user and can expire after 3 months, 6 months, 1 year, or at account closure.
- Keys stay active after the user who created them is deleted, as long as that user still has project access. Remove keys when people leave.
- The product page's AI features (redaction, translation, search) are Ideals features. They do not replace Glean.
- Unverified: whether the API works on rooms where the seller gave us a login only (no corporate account on the seller side). For those rooms, the Ideals API adapter does not apply. Browser login with MFA would be a separate adapter, and it is fragile.
- Other data room vendors will have their own auth and API rules. Each adapter must be checked against its vendor before it is built.

## Manifest

One record per file, keyed by `room_id` + `file_id`. Owned by the processing unit. Stores metadata only.

| Field | Purpose |
|---|---|
| `source_type` | Which adapter, e.g. `ideals` |
| `room_id` | Data room the file came from |
| `file_id` | Source file ID, stable across runs |
| `path` | Folder path inside the room |
| `size` | Byte size, quick change check |
| `modified` | Source last-modified time |
| `sha256` | Content hash, confirms real change |
| `sink_target` | SharePoint location of the copy |
| `status` | `active`, or `removed` if gone from room |
| `last_seen_run` | Run ID when file last appeared |
| `last_synced` | Time it was last written to SharePoint |
| `revision` | Source version or revision ID, if the room provides one |
| `prev_sha256` | Hash of the previous synced copy, kept for diffing |

Not stored in the manifest: file contents, credentials, API keys, or secret values. Run history (added, updated, flagged, errors) goes in the separate run log.

```mermaid
erDiagram
    ROOM ||--o{ MANIFEST_FILE : contains
    RUN ||--o{ MANIFEST_FILE : last_seen_in
    ROOM {
        string room_id
        string source_type
    }
    MANIFEST_FILE {
        string file_id
        string path
        int size
        datetime modified
        string sha256
        string sink_target
        string status
        string last_seen_run
        datetime last_synced
        string revision
        string prev_sha256
    }
    RUN {
        string run_id
    }
```

## Change detection

Cheapest check first. A download happens only when a cheap check says "maybe changed".

1. File missing from room listing: `removed`. No download.
2. `revision` present and differs: changed. Fetch.
3. `modified` or `size` differs: candidate. Fetch.
4. Nothing differs: unchanged. Skip.
5. For a candidate, compute `sha256` of the fetched bytes. Same as manifest: content unchanged, update `modified` only, no SharePoint write. Different: changed.
6. For a changed file: keep the previous copy (versions folder in SharePoint or local cache), set `prev_sha256`, write the new copy, then diff the content.

Content diff, by file type:

- Text and CSV: line diff.
- PDF, Word, Excel: extract text, then diff the text. Scanned PDFs have no text. Report "changed, no text diff" and link both versions.
- Other binary (images, CAD drawings): report "changed" with old and new size and hash only.

The run log records, per changed file: change kind (added, modified, removed), diff type used, count of added and removed lines or "no text diff", and link to the previous version.

Limits:
- `modified` can change with no content change (re-upload). The hash check handles it.
- Same size with different content is caught by the hash check only.
- Hashing needs the file bytes, so a file with no `revision` and no reliable `modified` costs one download per run.

```mermaid
flowchart TD
    A[File in listing?] -->|no| R[removed: flag, keep copy]
    A -->|yes| B{revision differs?}
    B -->|yes| F[Fetch]
    B -->|no| C{modified or size differs?}
    C -->|no| U[Unchanged: skip]
    C -->|yes| F
    F --> H{sha256 differs from manifest?}
    H -->|no| M[Update modified only]
    H -->|yes| P[Keep previous copy, set prev_sha256]
    P --> W[Write new copy to SharePoint]
    W --> T{File type}
    T -->|text, CSV| D1[Line diff]
    T -->|PDF, Word, Excel| D2[Extract text, diff]
    T -->|other binary| D3[Size and hash only]
    D1 --> LOG[Run log entry]
    D2 --> LOG
    D3 --> LOG
```

## Sync sequence (one room, one run)

```mermaid
sequenceDiagram
    participant G as Glean agent
    participant V as Secret store
    participant A as Source adapter
    participant P as Processing unit
    participant S as SharePoint sink
    participant L as Glean search
    G->>V: Resolve secret_ref for room
    G->>A: health()
    A-->>G: ok
    G->>A: list_files(room, since)
    A-->>P: Common file records
    P->>P: Compare to manifest and hashes
    P->>A: fetch(file) for new or changed
    A-->>P: File bytes
    P->>S: Write file to sink_target
    P->>P: Update manifest and run log
    S-->>L: Connector indexes library
```

## Fallback flow: browser ZIP download (no API)

Used while the API add-on is not enabled. It is a second source adapter (`ideals-browser-zip`) behind the same contract. `list_files` and `fetch` read from the unzipped local folder. Processing and sink layers do not change.

```mermaid
flowchart TD
    S[Scheduled run on an always-on machine] --> B[Open Chromium with saved profile]
    B --> U[Go to the room link from config]
    U --> L{Signed in?}
    L -->|no, session expired| AL[Alert owner to sign in with 2FA, stop]
    L -->|yes| D[Click Download, save whole-room ZIP]
    D --> Z[Unzip into a local staging folder]
    Z --> H[Hash every file, compare to manifest]
    H --> N{Result per file}
    N -->|new or changed| UP[Upload to SharePoint library]
    N -->|unchanged| SK[Skip]
    N -->|gone from ZIP| FL[Flag for review, do not delete]
    UP --> M[Update manifest and run log]
    FL --> M
    SK --> M
```

Decisions:

- **Login:** the plan assumes 2FA is turned off for a dedicated Ideals user (decision by Perimeter and the account owner). Scheduled runs sign in with that user's email and password, supplied by Perimeter to the script at runtime from a secret store or environment variable, and keep the session in a browser profile outside the repo. Credentials never go in the repo, config, or chat. If sign-in fails, shows a CAPTCHA, or the session expires, the run stops and alerts the owner. No workaround for bot detection. Without that decision, the safe variant is an attended sign-in with 2FA once, then session reuse. Session lifetime is not verified.
- **ZIP:** the room's Download button gives the whole project as one ZIP (confirmed by the user, not yet run by the script). Each run downloads everything.
- **Unzip:** locally. OneDrive and SharePoint have no API to extract a ZIP server-side.
- **Upload:** only new and changed files. Two routes. Microsoft Graph upload (needs an app registration and admin consent, large files need an upload session), or a staging folder watched by the OneDrive sync client (no Graph code, but the sync client runs on Windows and macOS only and has no official Linux client, so the machine must be Windows or macOS). Target a SharePoint library, not a personal OneDrive.
- **Idempotency is required.** Every run downloads the full room, so without hash comparison every run re-uploads everything. A second run on an unchanged room must change nothing.

**PROBLEM: bot detection or a CAPTCHA at sign-in.** Ideals' site already returns an empty 202 to non-browser clients. If sign-in shows a CAPTCHA or a bot check, the scheduled run stops and cannot continue. The plan does not work around it. Not verified: whether the real sign-in shows one. Test on the first run. If it does, the fallback is the attended sign-in.

Other risks: seller terms must allow bulk download. Ideals can suspend unusual or excessive automated use, and the room app tags requests with the signed-in user. ZIP size is unknown. Ideals may build the ZIP and deliver it later instead of an immediate download. Not seen yet.

### Feasibility (2FA off)

- **Scheduled run opens Chromium:** feasible. Needs an always-on machine with cron or Task Scheduler.
- **Go to the room link:** feasible.
- **Sign in with email and password:** feasible once 2FA is off. Open points:
  - Not verified whether the account may turn 2FA off. A room or corporate policy may force it on.
  - Turning 2FA off weakens the account. It is Perimeter's decision.
  - **Problem:** a CAPTCHA or bot detection at sign-in stops the run. No workaround is planned.
- **Download the whole-room ZIP:** feasible. Confirmed by the user, not yet run by the script.
- **Unzip:** locally. OneDrive and SharePoint cannot unzip server-side.
- **Upload to the SharePoint library:** feasible through Microsoft Graph, or through a folder watched by the OneDrive sync client (Windows and macOS only).
- **Idempotency:** required. Hash compare, upload new and changed, skip unchanged, flag removed.

### Prerequisites

- Bulk automated download approved by Micah (Perimeter). Confirm the approval also covers the seller's terms.
- A dedicated Ideals user for the script, so activity is traceable.
- 2FA turned off for that user, agreed by the account owner.
- Download rights for that user on the room.
- An always-on machine with Chromium and Node. Windows or macOS if the OneDrive sync client route is used.
- A secret store or environment variable that gives the password to the script at runtime.
- A SharePoint site and library for Glean, with write access for the upload.
- Either a Microsoft app registration with admin consent, or the OneDrive sync client on the machine (Windows or macOS only).
- Disk space for the ZIP and the unzipped copy.
- An alert channel for failed sign-ins, CAPTCHAs, and failed downloads.

Unknowns to check on the first run: ZIP size, whether the ZIP is immediate or delivered later, and how Ideals treats a daily whole-room download.

## Steps

1. Confirm with George

**1. Access and approvals**
- Bulk automated download is approved by Micah. Confirm it covers the seller's terms.
- Create a dedicated Ideals user for the script. 2FA off, agreed by the account owner. Download rights on the room.
- Ask the Ideals account manager to enable the API add-on and confirm the desktop app licence. This is the long-term route.

**2. Build the core (source-neutral)**
- Define the adapter contract and the common file record.
- Build the processing unit: manifest, hash compare, run log, alerts.
- Create the SharePoint site and one library per deal. Set permissions for Glean.
- Build the SharePoint sink: Microsoft Graph, or a folder watched by the OneDrive sync client (Windows and macOS only).

**3. Build the fallback adapter (browser ZIP, works now)**
- Finish the Playwright script (written, selectors not tuned yet): sign in, click Download, save the ZIP with size and sha256.
- Feed it the password at runtime from a secret store or environment variable.
- Unzip locally into a staging folder.
- Wrap it as the `ideals-browser-zip` adapter.

**4. First attended run**
- Check for a CAPTCHA or bot check at sign-in. If one appears, stop and use the attended sign-in with 2FA instead.
- Check whether the ZIP downloads at once or arrives later.
- Record the ZIP size and how long the session lasts.

**5. Verify**
- Test on one room. A second run on an unchanged room must change nothing.
- Run the first full copy. Confirm files open in SharePoint and Glean returns them in search.

**6. Schedule and roll out**
- Put the password in the secret store.
- Create the Glean agent with a schedule that loops over the room config.
- Set the alert channel for failed sign-ins, CAPTCHAs, and failed downloads.
- Add remaining rooms as access arrives. Add adapters for other room types only when a real room needs one.

**7. Later: switch to the API**
- When the add-on is enabled and a corporate owner creates a key, write the Ideals API adapter.
- Swap it in for the browser adapter. Processing and SharePoint output stay the same.

```mermaid
gantt
    title Rollout (durations are placeholders, to agree)
    dateFormat YYYY-MM-DD
    section 1 Access
    Dedicated user, 2FA off, download rights :a1, 2026-12-28, 3d
    Confirm approval covers seller terms     :a2, 2026-12-28, 3d
    Request API add-on (runs in background)  :a3, 2026-12-28, 20d
    section 2 Core
    Adapter contract and processing unit     :b1, 2026-12-28, 5d
    SharePoint site, library, sink           :b2, after b1, 4d
    section 3 Fallback adapter
    Finish Playwright script, unzip          :c1, after a1, 4d
    section 4 First attended run
    CAPTCHA, ZIP size, session checks        :d1, after c1, 2d
    section 5 Verify
    Idempotency test, full copy, Glean search :e1, after b2 d1, 3d
    section 6 Rollout
    Secret store, schedule, alerts           :f1, after e1, 3d
    Remaining rooms and new adapters         :f2, after f1, 10d
    section 7 Later
    API adapter swap-in (needs add-on)       :g1, after a3, 5d
```

## Before production (after the MVP works)

Not part of the MVP. Do these before the daily schedule goes live.

| # | Item | Why | Planned work |
|---|---|---|---|
| 1 | Mid-run session expiry | The sign-in check runs only at the start. If the session dies during a download, the script is not covered. | Re-check the session just before the download in M3, and sign in again if it expired. |
| 2 | Wrong password or 2FA turned on | The script fails with a timeout and a screenshot, and nobody is told. | Alert the owner on a failed sign-in. Belongs to the schedule milestone. |
| 3 | Session lifetime unknown | We cannot tell how often a full sign-in is needed. | Write one log line per run saying whether the session was reused or a new sign-in was needed. A few days of logs show the lifetime. |

## Open questions

- BLOCKED: no API access. The Ideals API is an Enterprise add-on. The add-on is not enabled on Perimeter's account (confirmed by user, 2026-12-18). Next: request the API add-on from the Ideals account manager (the API page has a "Request API add-on" option). Until then, the Ideals API adapter cannot run.
- Who owns the API key, and when does it expire? Key owner leaving breaks the sync.
- Does a Glean agent run have network access to Ideals and Graph, and can it read the secret store? Not verified. Test in step 7.
- Which other data room types will we meet, and does each allow API access? Unknown until the next room is named.
- Refresh frequency: daily proposed.
