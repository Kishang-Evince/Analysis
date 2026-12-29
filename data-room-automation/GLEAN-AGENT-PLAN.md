# Glean data room agent: build plan

Scope: the P1 and P2 features of groups A, B, and C in [GLEAN-FEATURES.md](GLEAN-FEATURES.md).

| Included | Features |
| ---------- | ---------- |
| P1 | A1 file link, A2 exact name check, A3 folder or type list, B1 changes, B2 sync health |
| P2 | B3 projects synced, B4 weekly digest, C1 request list check, C2 licence coverage |
| Not included | C3, and all of group D |

## Approaches considered

| Approach | Good | Bad |
| ---------- | ------ | ----- |
| 1. Glean search only | No sync changes | File lists can be incomplete, and no reliable links |
| 2. Lookup files written by the sync | Exact answers and working links | Needs some sync code and the library address |
| 3. Own search page | Full control | Most work, and drops Glean |

This plan assumes **approach 2**. Please confirm it.

```mermaid
flowchart LR
    R[Data rooms] --> S[Sync]
    S --> F[Project files]
    S --> I[Lookup files<br/>projects, folder lists, changes]
    F --> L[SharePoint library]
    I --> L
    T[Request list and<br/>facility list] --> L
    L --> A[Glean agent]
    A --> U[Administrator]
```

## Stages

```mermaid
flowchart TD
    S0[0. Prove Glean can read the library] --> S1[1. One folder per project]
    S1 --> S2[2. Lookup files and links]
    S2 --> S3[3. Agent with A and B]
    S3 --> S4[4. Weekly digest]
    S3 --> S5[5. Gap checks C1 and C2]
```

### Stage 0: prove the basics

- Use the synced seller files and sync logs already in OneDrive. Real seller data is approved for this build.
- Check Glean can see that OneDrive folder, or connect the SharePoint library. A Glean admin may be needed.
- Test: can the agent find a file, give a working link, read a table in a markdown file, and read a scanned PDF? How long until a new file appears?
- **Decision:** if a test fails, change the lookup file design before writing code.

#### Results, 28 Dec 2026, Glean chat over a personal OneDrive upload

| Test | Result |
| ------ | -------- |
| Glean sees the OneDrive files | Pass. Search finds files and sync logs by name |
| Find files and give links | Pass for the three Good Standing Certificates. The links point to the uploader's personal OneDrive |
| Read the file inventory table | Pass. 1,095 files, all synced, and the last row was returned |
| Read a scanned PDF | **Fail.** No page text for the one scan tried, only the file name |
| Time until a new file appears | Not measured. A run from about 1.5 hours earlier was already visible |

- In folder 1, 12 of 15 PDFs in the local copy have no text layer. Content answers (group D) and licence dates (C2) need OCR before upload, or must be limited to files with text.
- Sharing with other users needs a SharePoint library. Personal OneDrive links open only for people with access to that folder.
- The set includes staff injury reports. Decide who may see them before sharing.

### Stage 1: one folder per project

**Built.** It is done first, before stage 0, so the agent is set up on the final folder layout.

- The project name comes from the room address, so there is no new setting.
- Each project has its own ZIPs, manifest, `<Project>/Documents`, and `<Project>/_sync-logs`. Logs and the file inventory name the project.
- Tested on Ubuntu with two made up projects: neither marked the other's files as removed. Not yet run on Windows.
- Run once per project: `node run-sync.mjs --room=<documents page address>`. A list of rooms for the schedule is not built.
- If a seller renames a project, it syncs into a new folder. Two sellers with the same project name would share one.

This comes first because moving files later breaks links and change history.

### Stage 2: lookup files and links

The sync also writes these on every run:

| File | Holds | Serves |
| ------ | ------- | -------- |
| `_index/projects.md` | Project, file count, last successful run, status | B2, B3 |
| `<Project>/_index/<folder>.md` | File name, folder path, status, link | A1, A2, A3 |
| `<Project>/_index/changes.md` | Date, new, changed, removed, failed, skipped | B1, B4 |

- New setting for the library address, used to build each link.
- Done when every listed file has a link that opens it.

**Built.** `IDEALS_LIBRARY_URL` in `.env` is the web address of the sync folder, the one that holds the project folders. Links end in `?web=1`, the same form Glean uses for OneDrive files.

- Tested on Ubuntu with two made up projects. Not run on Windows, and no link built by the sync has been opened yet.
- A first sync records only the file count in `changes.md`, because the folder lists already hold every file.

### Stage 3: the agent, features A and B

- Knowledge: the library.
- Instructions: read lookup files first. Cite project, folder, and file name. State the last sync date. Say "not found in the synced files", never "does not exist".
- Conversation starters from the example questions.
- Test: a fixed question set, each answer compared with the manifest. All file names, counts, and links must match.

#### Built, 28 Dec 2026

The agent is **Data Room Assistant**, saved as a draft. It is not published or shared. Its text is in [GLEAN-AGENT-INSTRUCTIONS.md](GLEAN-AGENT-INSTRUCTIONS.md). Knowledge is the personal OneDrive `Perimeter` folder, memory is off, and it has four conversation starters.

| Question tested in Preview | Result |
| --- | --- |
| New or updated files | Answered, with the last sync time |
| All Good Standing Certificates | All three named. **No link per file**, only the folder |
| Is "Marnat - LP Certificate.pdf" there | Yes, with its folder |
| How many projects | One, shown as "Perimeter" |
| A file name that is not listed | "Not found in the synced files", with close names |

- The counts were not checked against the manifest, which is not on this machine.
- The OneDrive folder has no `_index` files yet, so the agent reads the file inventory. Upload the lookup files, then test links again. The project name should then be `Project Prosper`.
- Asking again for a link per file took several minutes and still gave none.

Retest after the new sync layout and lookup files reached OneDrive:

| Question tested in Preview | Result |
| --- | --- |
| All Good Standing Certificates, with links | Three named. **Two have a file link**, the Madkat one only the folder |
| Projects synced | One, `Project Prosper`, 416 files, last run 2026-12-28 09:48 UTC, OK |

#### Answers from Micah, 28 Dec 2026

- One Ideals login: yes, scope to one project for now. Sellers may not always use Ideals.
- 2FA or CAPTCHA on any seller room: no.
- Other data room vendors: yes, possible. Adapters come later.
- Glean access: limited per user, not every project for every user.
- Users need both: find files and answer from contents.
- Weekly email: not now. Glean chat only.
- Next: host the agent and share it with Micah.

- The missing Madkat link is not explained yet. Open `Project Prosper/_index/1 Corporate and Organizational.md` and check that its row has a link.

### Stage 4: weekly digest, B4

- A scheduled agent reads `changes.md` for each project and writes the last 7 days, grouped by project and folder.
- Sending email needs approval in Glean, so an unattended run can stop there. Test this first. The fallback is a digest the user opens in Glean.

### Stage 5: gap checks, C1 and C2

- C1 needs the deal team's diligence request list as a file in the library. The answer shows each item as found, possibly found, or not found, with the file link.
- C2 needs a facility list per project, and licence dates that Glean can read. If stage 0 shows scans cannot be read, C2 reports only whether a licence file exists, not whether it is current.
- Test both against a hand checked answer on one folder before anyone relies on them.

## What we need from others

| Need | From | Blocks |
| ------ | ------ | -------- |
| SharePoint site, library, and its address | Client admin | Stages 0 and 2 |
| Glean connector for that library | Glean admin | Stage 0 |
| Who may see which deal | Micah | Stage 1 |
| Diligence request list | Deal team | C1 |
| Facility list per project | Deal team | C2 |
| Digest recipients | Micah | Stage 4 |

## Risks

- If users may only see their own deal, each project needs its own permissions. The `projects.md` file would then show project names to everyone, so it needs review.
- Large folder lists may be read only partly by Glean. Split them by subfolder if stage 0 or 3 shows this.
- Nothing about the Windows run with many projects is tested.

## New agent on the shared Ideals folder, 29 Dec 2026

The old agent was removed. A new draft agent, `Data Room Assistant` (id `577a1fbd300a413a963d06964cae7046`), has its name, description and instructions set, and memory off. It is not published or shared.

The target is a folder named `Ideals` inside the shared SharePoint resource. The sync writes there, so `IDEALS_SYNC_DIR` must end in `Ideals` and `IDEALS_LIBRARY_URL` must be that folder's web address.

```mermaid
flowchart LR
    A[Ideals data room] --> B[Windows server sync]
    B --> C[Shared SharePoint folder: Ideals]
    C --> D[Glean index]
    D --> E[Data Room Assistant]
```

Test setup, 29 Dec: the `Ideals` folder is in the `PerimeterHealthcare` site on the `evincedevelopment` SharePoint (`ED-Share`). Glean crawls and indexes it. It is for testing only. A new SharePoint site will be provided for production.

The folder is added as the agent's only knowledge source. A first Preview question found no `_index/projects.md`, so no sync output is in the folder yet, or Glean has not indexed it.

Next:
1. Sync one test run into the `Ideals` folder (`IDEALS_SYNC_DIR` and `IDEALS_LIBRARY_URL` point at it).
2. After Glean indexes the files, retest: what is new, find a file with a link, check a name, list a folder, sync health.
3. For production, repoint the sync and the agent's knowledge to the new SharePoint.

### Check after the first sync, 29 Dec 2026

- SharePoint `Ideals` holds `_index` and `Project Prosper` (about 147 MB, 416 files, last run 06:59 UTC, OK).
- No extra connector is needed: the `ED-Share` connector already crawls the site.
- The agent cannot read the files yet, and a Glean search shows none of them. The folder appears to have been renamed from `Ideals Test`, so Glean may still hold the old paths.
- The folder lists say `no link`: `IDEALS_LIBRARY_URL` was empty for this run.
- Glean Assistant's timing guidance: changes can show in under two hours with webhooks, and the scheduled fallback is up to three days. Not verified for this site.

### Retest after the second sync, 29 Dec 2026

```mermaid
flowchart LR
    F[Files in the Ideals folder] --> I[Indexed by ED-Share]
    I --> P{Signed-in Glean user permitted?}
    P -->|No access| X[Search and agent see nothing]
```

- Lists, logs and PDFs are in the Ideals folder. A PDF was crawled and indexed by ED-Share.
- Glean access check for that PDF: **No access** for the signed-in Glean user. This is why the agent and search return nothing.
- Likely cause (not confirmed): the Glean user's email has no permission on the Evince test site.
- Agent knowledge is now the `ED-Sharepoint` source. The folder address was rejected ("Could not find a knowledge source matching the URL"). This is wider than the Ideals folder, so narrow it before publishing.
- Agent said a file was "not found" when it could not read the index. The instructions need to separate the two cases.
- File lists still show `no link`.

Resolution steps: `GLEAN-ACCESS-FIX.md`.
