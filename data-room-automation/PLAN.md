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
- The API supports uploading and downloading files to and from external platforms such as SharePoint. The same page lists project-level endpoints, but the endpoint reference is not public. Get it from the account manager or support@idealsvdr.com.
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

## Steps

1. Confirm with George and the account manager: API add-on enabled on Perimeter's account, endpoint reference, and key owner.
2. Confirm seller terms allow automated download, with legal.
3. Define the adapter contract and the common file record in code. Write the Ideals adapter against it.
4. Build the processing unit (manifest, hash check, run log, alerts) with no source-specific code.
5. Create the SharePoint site and one library per deal. Set permissions for Glean. Build the SharePoint sink.
6. Test on one room. A second run should change nothing.
7. Store the key in the vault. Create the Glean agent with a daily schedule that loops over the config.
8. Run the first full copy on the test room. Confirm files open and Glean returns them in search.
9. Roll out to remaining rooms as access arrives. Add adapters for other data room types only when a real room needs one.

```mermaid
gantt
    title Rollout (durations are placeholders, to agree)
    dateFormat YYYY-MM-DD
    section Access
    Confirm API add-on and endpoints :a1, 2026-12-21, 5d
    Confirm seller terms with legal   :a2, 2026-12-21, 10d
    section Build
    Adapter contract and Ideals adapter :b1, after a1, 5d
    Processing unit                     :b2, after b1, 4d
    SharePoint sink and library         :b3, after b2, 3d
    section Verify
    First full copy and Glean search    :c1, after b3, 2d
    Alerts, run log, config loop        :c2, after c1, 2d
    section Rollout
    Remaining rooms and new adapters    :d1, after c2, 10d
```

## Open questions

- Decided: the target room is on Perimeter's Ideals corporate account, so the Ideals API adapter applies. Still open: is the API add-on enabled on that account.
- Who owns the API key, and when does it expire? Key owner leaving breaks the sync.
- Does a Glean agent run have network access to Ideals and Graph, and can it read the secret store? Not verified. Test in step 7.
- Which other data room types will we meet, and does each allow API access? Unknown until the next room is named.
- Refresh frequency: daily proposed.
