# Superseded by run-sync.ps1, which runs the whole chain. Kept for sign-in only tests.
# Windows production launcher for milestone 1. Windows Task Scheduler runs this file.
# One-time setup on the server:
#   1. Install Node.js (LTS). In the playwright folder run:  npm install
#   2. Install the browser:  npx playwright-core install chromium
#   3. Create a .env file next to the script with IDEALS_USER and IDEALS_ROOM_URL.
#   4. Do the first sign-in with a visible window (run without -Headless) so the session is saved.
# After that the scheduled task can use -Headless. If the session expires, the run fails and
# the exit code is not zero, so the task history and the alert step can catch it.
param([switch]$Headless)

$ErrorActionPreference = 'Stop'
Set-Location (Split-Path -Parent $PSScriptRoot)

$flags = @()
if ($Headless) { $flags += '--headless' }

node m1-login-to-project.mjs @flags
exit $LASTEXITCODE
