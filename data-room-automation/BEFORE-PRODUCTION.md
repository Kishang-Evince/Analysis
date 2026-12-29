# Before production checklist

Do these after the MVP works and before the daily schedule goes live.
MVP means: the script signs in, selects all, downloads the ZIP, unzips it, finds changes, and copies files to the sync folder.

| # | Item | Why | Planned work | Status |
| --- | --- | --- | --- | --- |
| 1 | Mid-run session expiry | The sign-in check runs only at the start. If the session dies during a download, the script is not covered. | Re-check the session just before the download in M3, and sign in again if it expired. | Not started |
| 2 | Wrong password or 2FA turned on | The script fails with a timeout and a screenshot, and nobody is told. | Email on every run result is built. Still to do: test with the client's SMTP server on Windows. See [WINDOWS-SETUP-GUIDE.md](WINDOWS-SETUP-GUIDE.md#email-alerts). | Planned |
| 3 | Session lifetime unknown | We cannot tell how often a full sign-in is needed. | Write one log line per run saying whether the session was reused or a new sign-in was needed. A few days of logs show the lifetime. | Not started |
| 4 | Production downloads the whole project | Testing uses the first folder only (`npm run m3:first`). The compare step marks every file missing from the ZIP as Removed, so a partial ZIP in production would flag most of the room as removed. | Production run must use select-all (`npm run m3`) and the compare step should refuse a ZIP that has far fewer files than the manifest. | Not started |
| 5 | Library write access (client action) | If anyone else changes a file in the library before our copy syncs, OneDrive makes a conflict copy named like `name-SERVERNAME.pdf`, and Glean would index both. | The client sets the SharePoint library so only the sync account has Edit and every Glean user has Read only. Confirm it before the schedule goes live. | Not started |
| 6 | Removed or moved files | A file renamed or moved in Ideals shows up as one New plus one Removed. Today the old copy stays in the library, so the library holds a duplicate and a stale file that Glean may quote. | Move each Removed file inside the library into `_removed`, keeping its folder path, and rename it with the postfix `_deleted_at_<UTC timestamp>` before the extension, for example `Contract_deleted_at_20261224T103000Z.pdf`. The timestamp has no colons because Windows bans them. Nothing is hard deleted. This replaces the approved "flag only" behaviour. If the file comes back, it is copied as New to its original path. Open decision: exclude `_removed` from Glean indexing so answers never cite deleted documents. | Not started |
| 7 | Names that differ only by case | Windows and SharePoint treat `A.pdf` and `a.pdf` as one file, so a ZIP holding both would overwrite one of them. That must not happen. | Never overwrite. Keep both. The later name in sorted order gets the postfix `_case_dup` before the extension, so repeat runs stay stable. List it in the run log. | Not started |

## Where this came from

Found while testing the sign-in milestones on Ubuntu on 24 Dec 2026. The saved session was reused on a second run, and the stored password signed in again after the saved session was deleted.

## Also noted, not yet on the list above

These came up during testing. Add them above if you want them tracked.

- The Windows encrypted password file (set up with the Windows script) is untested. It needs the Windows server.
- The M1 screenshot was taken before the document rows loaded. The download step must wait for the rows.
