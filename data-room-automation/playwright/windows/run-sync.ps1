# Windows launcher for the full sync: sign in, download, unzip and compare, copy, write the run log.
# Task Scheduler runs this file with no switches, which means headless and no questions.
# For a manual test run, add -Visible so the browser window shows and the script asks before it downloads.
#
#   run-sync.ps1                         scheduled mode, headless
#   run-sync.ps1 -Visible -First         attended test, folder 1 only, asks y/N
#   run-sync.ps1 -Visible -First -Yes    attended test, folder 1 only, no question
#   run-sync.ps1 -Visible -Folders 3     attended test, folders 1 to 3, asks y/N
#   run-sync.ps1 -SkipDownload           reuse the newest ZIP, handy for testing the later steps
#
# A launcher log goes to <install root>\logs\run-<date time>.log in scheduled mode.
# The exit code is the exit code of the sync, so Task Scheduler history shows a failure as not zero.
param(
    [switch]$Visible,
    [switch]$First,
    [ValidateRange(1, 25)][int]$Folders,
    [switch]$Yes,
    [switch]$SkipDownload
)

$ErrorActionPreference = 'Stop'

# Installed layout is C:\ideals-sync\app with browsers and logs next to it. Run from the repo, the app folder is the root.
$app = Split-Path -Parent $PSScriptRoot
$root = if ((Split-Path -Leaf $app) -eq 'app') { Split-Path -Parent $app } else { $app }
Set-Location $app

# Chromium lives in a shared folder so the task finds it whichever user installed it.
$browsers = Join-Path $root 'browsers'
if (Test-Path $browsers) { $env:PLAYWRIGHT_BROWSERS_PATH = $browsers }

$flags = @()
if (-not $Visible) { $flags += '--headless', '--yes' }
elseif ($Yes) { $flags += '--yes' }
if ($Folders) { $flags += "--first=$Folders" }
elseif ($First) { $flags += '--first' }
if ($SkipDownload) { $flags += '--skip-download' }

if ($Visible) {
    # Attended run. Output goes straight to the console so the y/N question shows at once.
    & node run-sync.mjs @flags
    exit $LASTEXITCODE
}

$logDir = Join-Path $root 'logs'
New-Item -ItemType Directory -Force -Path $logDir | Out-Null
$log = Join-Path $logDir ('run-{0:yyyy-MM-dd-HHmm}.log' -f (Get-Date))
Add-Content -Path $log -Value ('Started ' + (Get-Date -Format o)) -Encoding UTF8

# Native programs write progress to stderr, which would stop the script if errors were set to Stop.
$ErrorActionPreference = 'Continue'
& node run-sync.mjs @flags 2>&1 | ForEach-Object {
    $line = "$_"
    Add-Content -Path $log -Value $line -Encoding UTF8
    Write-Output $line
}
$code = $LASTEXITCODE
Add-Content -Path $log -Value ("Finished with exit code $code at " + (Get-Date -Format o)) -Encoding UTF8

# Keep 30 days of launcher logs.
Get-ChildItem -Path $logDir -Filter 'run-*.log' |
    Where-Object { $_.LastWriteTime -lt (Get-Date).AddDays(-30) } |
    Remove-Item -Force

exit $code
