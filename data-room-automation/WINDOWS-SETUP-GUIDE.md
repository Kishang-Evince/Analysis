# Windows server setup guide

How to install the Ideals data room sync on the Windows server, test it, and run it day to day. The design and the risks are in [WINDOWS-PLAN.md](WINDOWS-PLAN.md).

The Windows scripts in this guide are written but not yet run on a Windows server. Treat the first setup as a test, and report anything that differs.

## What gets set up

```mermaid
flowchart LR
    A[Prepare the VM<br/>and accounts] --> B[Install Node.js]
    B --> C[Copy the scripts<br/>run setup.ps1]
    C --> D[Sign in OneDrive<br/>and sync the library]
    D --> E[Test run<br/>folder 1, visible]
    E --> F[Test run<br/>folder 1, headless]
    F --> G[One full run<br/>with approval]
    G --> H[Turn on<br/>the daily task]
```

## Before you start

Ask the client for these. Nothing works without them.

| Need | Detail |
| ------ | -------- |
| Virtual machine | Windows Server 2025, 2 vCPU, 8 GB RAM, 100 GB disk, preferably in the client's Azure |
| Network | Outbound HTTPS (443) to `idealsvdr.com` and Microsoft 365. No inbound ports |
| Windows user | One user that will stay signed in, for example `svc-ideals-sync`. It runs the task and the OneDrive app |
| Remote access | RDP access to the VM for the person doing the setup |
| SharePoint | A site and a document library for the Ideals documents, for example "iDeals Documents" |
| Microsoft 365 sync account | A licensed user with Edit access to that library. OneDrive signs in with it |
| Glean readers | The people who use the Glean agent, with Read access to the library only |
| Ideals login | The Ideals email and password with download rights on the room, plus the room documents URL |

Keep the library writable by the sync account only. If anyone else edits a file there, OneDrive can create a second copy and Glean will index both.

## Step 1: Install Node.js

1. Sign in to the server as the Windows user from the table above.
2. Install the Node.js LTS version from nodejs.org. It must be version 22 or newer.
3. Open a new PowerShell window and check it:

```powershell
node --version
```

1. Install the Microsoft Visual C++ Redistributable (x64). Chromium will not start without it. A fresh Windows machine often lacks it, and Playwright then warns that `msvcp140_1.dll` is missing:

```powershell
winget install --id Microsoft.VCRedist.2015+.x64 -e
```

If `winget` is not available, download and run `vc_redist.x64.exe` from <https://aka.ms/vs/17/release/vc_redist.x64.exe>. Then open a new PowerShell window.

## Step 2: Copy the scripts

Copy the `playwright` folder from this repository to the server, for example to `C:\temp\playwright`. Do not copy `node_modules`, `downloads`, `state`, `staging`, `sync-folder`, or any `.env` file. The last ones hold client documents or secrets.

## Step 3: Run the setup script

1. Right-click PowerShell and choose **Run as administrator**. You must be signed in as the sync user.
2. Run:

```powershell
cd C:\temp\playwright\windows
.\install.cmd
```

`install.cmd` is the one command for a fresh server. It starts `install.ps1` with the execution policy relaxed for that run, so the "not digitally signed" error cannot happen. `install.ps1` then removes the "downloaded from the internet" mark from the copied files and runs `setup.ps1`. Last, it starts Chromium once to prove the browser works. You only need Step 2 (copy the scripts) first. Step 1 happens by itself: the Visual C++ Redistributable and Node.js install automatically, so do Step 1 by hand only if `install.cmd` reports that it failed.

It asks for three things:

- The Ideals password. The prompt hides what you type. It is stored encrypted for this Windows user on this machine only.
- The Ideals sign-in email and the room documents URL.
- The full path of the OneDrive folder for the library. If you do not have it yet, press Enter and fix `IDEALS_SYNC_DIR` in the `.env` file later.

It then does all of this:

- Creates `C:\ideals-sync` with `app`, `browsers`, and `logs` folders.
- Copies the scripts and installs their dependencies.
- Installs the Chromium browser into `C:\ideals-sync\browsers`.
- Turns on long path support and checks it with a path over 300 characters.
- Writes `C:\ideals-sync\app\.env` without any password in it.
- Registers the Task Scheduler task `Ideals data room sync`, daily at 02:00, **disabled**.

To use another time, add `-RunTime 05:30`, for example `.\install.cmd -RunTime 05:30`. Node.js is installed with winget when it is missing. If the server has no winget, install Node.js 22 or newer by hand (Step 1) and run `install.cmd` again.

### If PowerShell says the script is not digitally signed

Run this in the same window first. It lasts only for that window:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

### Installing Playwright by hand

`setup.ps1` already installs Playwright and Chromium. Do these steps only when you run the scripts straight from the copied folder and skip `setup.ps1`:

```powershell
cd C:\temp\playwright
npm.cmd ci
npx.cmd playwright-core install chromium
```

`npm.cmd ci` installs `playwright-core` and `adm-zip` from the lock file. The second line downloads the Chromium browser. Use `npm.cmd` and `npx.cmd`, not `npm` and `npx`, because the `.ps1` versions are blocked by the same execution policy.

If the long path check warns, restart the server and run `setup.ps1` again. It is safe to repeat.

## Step 4: Set up OneDrive

The setup script does not do this part.

The script does not upload anything itself. It copies files into a local folder, and the OneDrive app uploads them to SharePoint. The same account can be used for SharePoint and OneDrive, as long as it can edit the site.

1. Sign in to the OneDrive sync app with the Microsoft 365 sync account, as the Windows user that runs the daily task.
2. In Edge, open the SharePoint site, then the library or folder that should receive the files. Click **Sync** and allow OneDrive to open. If you use **Add shortcut to OneDrive** instead, the folder appears under your OneDrive folder. Open the folder in File Explorer and copy its path from the address bar.
3. Open `C:\ideals-sync\app\.env` and check that `IDEALS_SYNC_DIR` is exactly that folder.
4. In the same `.env`, set `IDEALS_LIBRARY_URL` to the web address of that folder, for example `https://<tenant>.sharepoint.com/sites/<site>/<library>`. Without it, the file lists Glean reads have no links.
5. Keep that Windows user signed in. Set the server to sign it in automatically after a restart, and close RDP windows with Disconnect, never Sign out. Check the client's security policy allows automatic sign-in.

## Step 5: Test, in this order

Stop at the first problem. Each project has its own folder in the library, named from the room address, for example `Project Prosper`. Each run writes its result into that folder under `_sync-logs`. The `_sync-logs` paths in this guide are inside the project folder.

If an earlier version of the scripts already synced to this folder, delete the old `Documents` and `_sync-logs` at its top level. Otherwise every file shows twice.

**Test 1, visible window, folder 1 only.** This also shows whether Ideals asks for a CAPTCHA or a 2FA code.

```powershell
C:\ideals-sync\app\windows\run-sync.ps1 -Visible -First
```

Answer `y` when asked. If a CAPTCHA or a 2FA page appears, stop and tell the team. Do not try to get around it.

**Check:** the files appear in the OneDrive folder, then in SharePoint. `_sync-logs\sync-log.md` shows an OK entry.

**Test 2, hidden window, folder 1 only.** This is the mode the daily task uses.

```powershell
C:\ideals-sync\app\windows\run-sync.ps1 -First
```

It downloads without asking, because it assumes a scheduled run.

**Test 3, run it again.** The log must report 0 files copied. If it copies files again, stop.

**Test 4, one full-project run.** Do this only with the team's approval. It downloads every folder and can be large.

```powershell
C:\ideals-sync\app\windows\run-sync.ps1 -Visible
```

Note the ZIP size, the time it took, and the disk space used.

## Step 6: Turn on the daily task

Only after the tests pass.

```powershell
Enable-ScheduledTask -TaskName 'Ideals data room sync'
Start-ScheduledTask -TaskName 'Ideals data room sync'
```

The second line starts it once now. Check the result in Task Scheduler, under Last Run Result. A result of 0 means success.

`Start-ScheduledTask` downloads the whole project, so run it only after Test 4 is approved.

### Task Scheduler commands

The setup script registers the task, so you do not create it by hand. It runs `windows\run-sync.ps1` hidden, daily, only while the task user is signed in. Run these in PowerShell as Administrator.

| Need | Command |
| --- | --- |
| Register the task at another time (from `playwright\windows` in the copied folder) | `powershell -ExecutionPolicy Bypass -File .\setup.ps1 -RunTime '06:00'` |
| Change only the time | `Set-ScheduledTask -TaskName 'Ideals data room sync' -Trigger (New-ScheduledTaskTrigger -Daily -At '06:00')` |
| Turn on | `Enable-ScheduledTask -TaskName 'Ideals data room sync'` |
| Run once now | `Start-ScheduledTask -TaskName 'Ideals data room sync'` |
| Stop a running task | `Stop-ScheduledTask -TaskName 'Ideals data room sync'` |
| Turn off | `Disable-ScheduledTask -TaskName 'Ideals data room sync'` |
| Last result and next run | `Get-ScheduledTaskInfo -TaskName 'Ideals data room sync'` |

Running the setup script again leaves the task disabled, so turn it on again afterwards. To use the screen instead, open `taskschd.msc` and look under Task Scheduler Library.

## Email alerts

Every finished run sends one email, on success and on failure. It has the result and file counts. A failure email also has the failed step, the reason and the technical trace (last 40 lines of that step). It also says what to check first, and attaches the full output of the run as a `.log` file. Passwords and URL query strings are masked in both. The trace can hold server paths and file names, so send it only to people who may see them.

1. Copy the new scripts to the server and run `install.cmd` again. Setup asks for the SMTP host, port, username, from email, from name, recipients and password. It adds them to `.env` and stores the password encrypted.
2. Send a test mail:

   ```powershell
   cd C:\ideals-sync\app
   node notify.mjs --test
   ```

- Change the mail password later: `C:\ideals-sync\app\windows\set-secret.ps1 -Smtp`, as the task user.
- Leave the SMTP host empty to send no email.
- TLS is required (port 587 or 465). Microsoft 365 often has username and password SMTP sign-in turned off. The mail admin must allow it for that mailbox.
- No mail arrives if the server is off or the task does not start. A missing daily success mail means: check the server.

## Day to day

| Task | How |
| ------ | ----- |
| See what the last run did | Open `_sync-logs\sync-log.md` in the library. The newest run is at the top |
| See every file and its status | Open `_sync-logs\file-inventory.md` |
| See the full list of changed files | Open the newest file in `_sync-logs\runs` |
| See the launcher output | Open the newest file in `C:\ideals-sync\logs` |
| Run it by hand | `C:\ideals-sync\app\windows\run-sync.ps1` for a hidden run, or add `-Visible` to watch |
| Check that OneDrive is uploading | Look at the OneDrive icon in the system tray. It must show it is up to date, not paused and not signed out |
| Change the Ideals password | Run `C:\ideals-sync\app\windows\set-secret.ps1` as the same Windows user |
| Change the room or the library folder | Edit `C:\ideals-sync\app\.env` |

## When something goes wrong

| What you see | Likely cause | What to do |
| -------------- | -------------- | ------------ |
| Task Scheduler shows a result that is not 0 | The run failed | Read the newest file in `C:\ideals-sync\logs` and the top entry of `sync-log.md` |
| Log says the sign-in failed | Wrong password, or Ideals turned 2FA on | Check the password with `set-secret.ps1`. If 2FA is on, tell the team |
| Playwright warns "Host system is missing dependencies" and names `msvcp140_1.dll` | The Visual C++ Redistributable (x64) is not installed | Install it as in Step 1, then run `npx.cmd playwright-core install chromium` again |
| Log says Chromium was not found | The browser folder is wrong for this user | Run `setup.ps1` again as the task user |
| Files appear in the OneDrive folder but not in SharePoint | OneDrive is paused, signed out, or the user is signed out of Windows | Open the OneDrive app and sign in again. Keep the Windows session signed in |
| A file is listed as skipped | Its name or path is not allowed in Windows or SharePoint | See the skipped list in the log. Ask the data room owner to rename it |
| `.env` values are not read | The file was saved with a byte order mark or in another encoding | Save it as UTF-8 without BOM, or delete it and run `setup.ps1` again |
| The task never starts | It is still disabled, or the user is not signed in | Run `Get-ScheduledTask 'Ideals data room sync'` and check State and the signed-in user |

## Not yet verified

- None of the Windows scripts have run on a Windows server.
- Whether Ideals shows a CAPTCHA or a 2FA page at sign-in from the server.
- How long the saved Ideals session lasts, and the size of a full-project ZIP.
- Whether endpoint protection on the server blocks the headless browser.
- Old ZIPs in `downloads` are not deleted yet. Watch the disk space until that is built.
