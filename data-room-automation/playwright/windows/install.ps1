# One command for a fresh Windows server. Start it with install.cmd, in a window opened with "Run as administrator",
# signed in as the Windows user that will run the daily task.
#
#   install.cmd                          install everything and set up the daily task at 02:00 (registered disabled)
#   install.cmd -RunTime 05:30           pick another daily time
#   install.cmd -SkipTask                do everything but register the daily task
#
# It unblocks the copied files, then runs setup.ps1, which installs the Visual C++ Redistributable, Node.js, the
# dependencies and Chromium, turns on long paths, stores the password, writes .env and registers the task.
# Last, it starts Chromium once to prove the browser works. It does not sign in to Ideals or download anything.
param(
    [string]$Root = 'C:\ideals-sync',
    [string]$RunTime = '02:00',
    [switch]$SkipTask
)

$ErrorActionPreference = 'Stop'
$windows = $PSScriptRoot
$source = Split-Path -Parent $windows

# Files copied from another machine carry a "downloaded from the internet" mark, which makes PowerShell refuse
# to run them. Remove the mark from the scripts in this folder.
Get-ChildItem -Path $source -Recurse -File -Include '*.ps1', '*.mjs', '*.json', '*.cmd' |
    Where-Object { $_.FullName -notmatch '\\node_modules\\' } |
    Unblock-File

# Run the real setup. -InstallNode lets it install Node.js with winget when it is missing.
& (Join-Path $windows 'setup.ps1') -InstallNode @PSBoundParameters

# Prove Chromium starts. A missing system library shows up here and not at the first scheduled run.
Write-Host ''
Write-Host '== Checking that Chromium starts' -ForegroundColor Cyan
$app = Join-Path $Root 'app'
$check = "const { chromium } = require('playwright-core'); (async () => { const b = await chromium.launch({ headless: true }); console.log('Chromium ' + b.version()); await b.close(); })().catch(e => { console.error(e.message); process.exit(1); })"
Push-Location $app
try {
    & node -e $check
    if ($LASTEXITCODE -ne 0) { throw 'Chromium did not start. Read the message above. A missing library usually means the Visual C++ Redistributable needs a restart of the server.' }
} finally { Pop-Location }
Write-Host '   Chromium starts' -ForegroundColor Green

# Tell the person running the install how to watch a run in a visible Chromium window (headless off).
Write-Host ''
Write-Host 'Install finished. To watch a run in a visible Chromium window (headless off):' -ForegroundColor Cyan
Write-Host "   $windows\run-sync.ps1 -Visible -First" -ForegroundColor White
Write-Host '   A visible run asks y/N before it downloads. Answer n to stop before any download.'
Write-Host '   Without -Visible the run is headless and asks no questions, which is how the daily task runs.'
Write-Host '   -First limits the run to folder 1. Leave it out only after the team approves a full-project run.'
