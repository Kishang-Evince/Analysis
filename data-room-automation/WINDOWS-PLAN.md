# Windows production plan

The sync script is tested on Ubuntu with folder 1 only. Production runs on a Windows Server 2025 VM. This plan lists what is already Windows-ready, what must change, how the setup file works, and how we prove it on the server before the daily schedule goes live.

Nothing here has run on Windows yet. Every "works" below is a code reading or an Ubuntu test, and each is marked as such.

## How it runs on the server

```mermaid
flowchart TD
    T[Task Scheduler<br/>daily, runs as the sync user] --> L[run-sync.ps1<br/>launcher with log file]
    L --> J[run-sync.mjs]
    J --> S1[Sign in<br/>Chromium headless<br/>saved profile + DPAPI password]
    S1 --> S2[Download project ZIP<br/>to downloads]
    S2 --> S3[Unzip + compare<br/>to staging + manifest]
    S3 --> S4[Copy New and Changed<br/>into the OneDrive folder]
    S4 --> O[OneDrive sync app<br/>uploads to SharePoint]
    O --> G[Glean indexes the library]
    J --> LOG[_sync-logs in the library<br/>summary + per-run detail]
```

One codebase serves both systems. Ubuntu stays the test bench. Windows is production. The only differences are paths, the password source, and the launcher.

## What is already Windows-ready

| Area | State | Evidence |
| ------ | ------- | ---------- |
| Browser profile folder | Uses `%LOCALAPPDATA%\ideals-pw-profile` on Windows | Code reading only |
| Password source | `.env` first, then a DPAPI-encrypted file read through PowerShell | Code reading only. `windows/set-secret.ps1` writes the file |
| Path joins and ZIP safety check | Use `path.resolve` and `path.sep`, so they work with backslashes | Code reading only |
| Starting child steps | `spawn(process.execPath, ...)`, no shell | Code reading only |
| Destination folder | Set by `IDEALS_SYNC_DIR`, created if missing | Tested on Ubuntu |
| Download wait | 30 minutes, sign-in wait 10 minutes | Ubuntu run. Large full-project size unknown |

## What must change before production

| # | Risk on Windows | Planned fix | Priority |
| --- | ----------------- | ------------- | ---------- |
| 1 | **Long paths.** The longest file in folder 1 has a 186 character relative path. With plausible server roots the full path is about 232 characters in staging and 240 in the library. Windows stops at 260 by default. The full project has 25 folders and will be longer | Setup turns on `LongPathsEnabled`. Install under a short root such as `C:\ideals-sync`. The unzip step skips any path over 350 characters, which leaves room for the site prefix inside the SharePoint limit of 400. `IDEALS_MAX_PATH` changes it. **Built, tested on Ubuntu only** | High |
| 2 | **Invalid file names.** Windows and SharePoint reject `" * : < > ? \ | `, a trailing dot or space, names such as`CON` or `NUL`, and names that start with`~$`. Today one such name would stop the unzip step and fail the whole run. The 16 files in folder 1 have none | Unzip skips the file, records it as Skipped with the reason, and the run continues. The run log, the per-run detail file, and the inventory list skipped files so nothing is lost silently. **Built and tested on Ubuntu with a test ZIP** | High |
| 3 | **Browser install location.** `npx playwright-core install chromium` puts Chromium in the installing user's profile. A scheduled task running as another user cannot find it | Setup sets `PLAYWRIGHT_BROWSERS_PATH=C:\ideals-sync\browsers` and installs there. The launcher sets the same value. **Written, not run on Windows** | High |
| 4 | **Wrong launcher.** `windows/run-m1.ps1` calls only the old M1 script | New `windows/run-sync.ps1` runs `run-sync.mjs --headless --yes`, writes a dated log under `C:\ideals-sync\logs`, and returns the exit code. **Written, not run on Windows** | High |
| 5 | **Overlapping runs.** A long download could still be running at the next start, and two runs would fight over the profile and the manifest | Task setting "Do not start a new instance". Time limit 3 hours. Setup registers the task disabled until the tests pass. **Written, not run on Windows** | High |
| 6 | **Disk fills.** ZIPs in `downloads` are never deleted. The full project may be large and the VM has 100 GB | After a successful run keep the newest 2 ZIPs and delete older ones. Not built | Medium |
| 7 | **OneDrive not running.** If the sync app is stopped or signed out, files land in the folder and never upload, and the run still says OK | Before copying, check that the OneDrive process runs and warn in the run log if not. Not built | Medium |
| 8 | **Upload not confirmed.** The approved plan says the next run verifies that yesterday's files are in SharePoint. The sync app gives no simple status to a script | Open question below. Choice is a read-only Microsoft Graph check, or accept the process check from item 7 | Medium |
| 9 | **Case-insensitive names.** Windows and SharePoint treat `A.pdf` and `a.pdf` as one file. A ZIP holding both would overwrite one | Never overwrite. Keep both files, and give the later name in sorted order the postfix `_case_dup`. Log it. Tracked as item 7 in BEFORE-PRODUCTION.md | Medium |
| 10 | **Alerts.** Failures exit non-zero and show in Task Scheduler history, but nobody is told | Email on success and failure through the client's SMTP server. See [Email alerts](#email-alerts-over-smtp). Planned, not built | After first run |

Items 1 to 5 block the first scheduled run. Items 6, 7 and 9 should be done before the schedule is turned on. Items 8 and 10 can follow.

## Email alerts over SMTP

The client will provide an SMTP server. Every finished run sends one email, on success and on failure. Status: built. Tested on Ubuntu against a local test mail server with TLS: test mail, success, failed step, wrong SMTP password. Not yet run on Windows or against the client's server.

```mermaid
flowchart LR
    A[Run ends] --> B{Cancelled by a person?}
    B -- Yes --> Z[No email]
    B -- No --> C{SMTP_HOST set?}
    C -- No --> W[Warn in the log]
    C -- Yes --> D{Result}
    D -- OK --> E[Success email]
    D -- Failed --> F[Failure email with the failed step]
    E --> G[Send to ALERT_TO, else the sender]
    F --> G
    G -- Send fails --> W
```

## Settings

| Setting in `.env` | Meaning |
| --- | --- |
| `SMTP_HOST`, `SMTP_PORT` | Client's server. Port 587 (STARTTLS) by default, 465 also supported. TLS is required |
| `SMTP_USER` | Sign-in name |
| `SMTP_FROM` | Sender address. Empty means `SMTP_USER` |
| `SMTP_FROM_NAME` | Sender name shown in the inbox. Empty means `Ideals sync` |
| `ALERT_TO` | Recipients, comma separated. Empty means the sender's own mailbox |
| `SMTP_PASSWORD` | Testing only. On Windows the password is stored encrypted, like the Ideals password |

## Email content

- Subject: `[Ideals sync] OK - <project> - <date time> UTC`, or `FAILED` in place of `OK`.
- Body: the result, the failed step, counts of new, changed, unchanged and removed files, files copied and failed, and the duration.
- A failure email adds the reason and the technical trace (last 40 lines of the failed step). It also has a what-to-check line and the full run output attached as a log. Passwords and URL query strings are masked.
- The trace can hold server paths and file names, so recipients must be people allowed to see them.

## Changes to build

1. `playwright/notify.mjs`: builds and sends the mail with `nodemailer` (new dependency, Node has no SMTP client). `node notify.mjs --test` sends a test mail.
2. `run-sync.mjs`: call it at the end of a run, and on the early exit for a bad destination folder. A mail that cannot be sent is logged and does not change the exit code. Send timeout 30 seconds.
3. `windows/setup.ps1` and `set-secret.ps1`: ask for the SMTP settings and store the password encrypted.
4. `.env.example`, `install.sh` and the setup guide: add the new settings.
5. Test on Ubuntu against a test mailbox: one success, one forced failure, one wrong SMTP password. Then repeat on the server.

**Limit:** no email is sent if the server is off, the task does not start, Node fails to start, or the task is stopped at the 3 hour limit. The daily success email covers this: if none arrives by the expected time, check the server.

## The setup file

One PowerShell script, `windows/setup.ps1`. Run it once, as the sync user, in an elevated window. It can be re-run safely. Each step checks first and skips what is done.

```mermaid
flowchart TD
    A[Start setup.ps1<br/>as the sync user, elevated] --> B{Node.js 22 or newer?}
    B -- no --> B1[Stop and print the install step<br/>or try winget when present]
    B -- yes --> C[Create C:\ideals-sync<br/>app, browsers, logs]
    B1 --> C
    C --> D[Copy the app files<br/>then npm ci]
    D --> E[Set PLAYWRIGHT_BROWSERS_PATH<br/>install Chromium there]
    E --> F[Turn on LongPathsEnabled]
    F --> G[Ask for the Ideals password<br/>store it with DPAPI]
    G --> H[Create .env if missing<br/>email, room URL, sync folder]
    H --> I[Register the Task Scheduler task<br/>daily, no overlap, 3 hour limit]
    I --> J[Print a checklist<br/>OneDrive sign-in, first run]
```

What it does not do:

- It does not install or sign in the OneDrive sync app. The client's sync account must do that in its own session.
- It does not read or print the password. It asks for it with a secure prompt.
- It does not start a download. The first run is a separate, deliberate step.

Inputs it asks for: Ideals email, room URL, the OneDrive library folder path, and the daily run time.

## Server layout

```text
C:\ideals-sync\
  app\        scripts, node_modules, .env, state, staging, downloads
  browsers\   Chromium for Playwright
  logs\       one launcher log per run
%LOCALAPPDATA%\ideals-pw-profile\   saved browser session
%LOCALAPPDATA%\ideals-secret.txt    DPAPI-encrypted password
<OneDrive folder>\                  the synced SharePoint library
```

The profile and the secret file belong to the Windows user who runs the task. Chromium also encrypts its cookies for that user. Copying them to another user or machine breaks them, so the first sign-in and the secret must be created on the server as the task user.

## Task Scheduler settings

- Runs as the sync user, "only when the user is logged on". The OneDrive sync app needs that session anyway.
- The server logs that user in automatically after a restart and disconnects the session, never signs it out.
- Action: `powershell.exe -NoProfile -ExecutionPolicy Bypass -File C:\ideals-sync\app\windows\run-sync.ps1`.
- Multiple instances: ignore new. Time limit: 3 hours. Start when available after a missed run: on.

## How we prove it on Windows

Each step needs a person at the server. Stop at the first failure.

1. **Path check.** Run setup on the VM and confirm long paths and the browser folder.
2. **Sign-in.** Run `run-sync.ps1` headed once with `--first`. Confirm the secret file works and the saved session is created.
3. **One-folder run.** Run the full chain with `--first`. Confirm files appear in the OneDrive folder and then in SharePoint.
4. **Headless run.** Repeat headless. This is the mode the task uses.
5. **Second run changes nothing.** Confirm the log reports 0 copied.
6. **Task Scheduler.** Start the task by hand, then let it run on its schedule once.
7. **Name edge cases.** Put a file with an invalid name into a test ZIP path and confirm it is skipped and logged.
8. **Full project.** Only after approval, run select-all once and check the size, time, and disk use. The schedule uses the full project.

## Open questions

- Does the client allow `winget` on the VM, or do we install Node.js from the MSI by hand? Not verified that winget is present on Windows Server 2025.
- Graph check for upload confirmation (item 8): is a read-only app registration allowed, or do we accept the OneDrive process check?
- Does the sync user need to stay signed in through patching reboots? The automatic sign-in covers it, but the client's security policy may block automatic sign-in.
- SMTP details for alerts: from email, from name, host, port, username, password, and recipients. Does the server accept username and password sign-in? Microsoft 365 often has it turned off.
- Does endpoint protection on the VM block a headless Chromium? Not known until the first run.

## Next steps

1. Review this plan.
2. Build items 1 to 5: Windows-safe unzip, long path and name checks, `run-sync.ps1`, and `setup.ps1`.
3. Test the unzip changes on Ubuntu using Windows path rules, then test everything else on the VM.
4. Return to the Glean agent work once the first Windows run passes.
