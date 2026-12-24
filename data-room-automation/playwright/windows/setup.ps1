# One-time setup of the Ideals data room sync on the Windows server.
#
# Run it once, as the Windows user that will run the daily task, in a window opened with "Run as administrator".
# It is safe to run again. Each step checks first and skips what is already done.
#
#   .\setup.ps1                         full setup with the daily task at 02:00
#   .\setup.ps1 -RunTime 05:30          pick another daily time
#   .\setup.ps1 -InstallNode            try to install Node.js with winget when it is missing
#   .\setup.ps1 -SkipTask               set everything up but do not register the daily task
#
# It does not install or sign in the OneDrive sync app, and it does not start a download.
param(
    [string]$Root = 'C:\ideals-sync',
    [string]$RunTime = '02:00',
    [switch]$InstallNode,
    [switch]$SkipTask
)

$ErrorActionPreference = 'Stop'
try { Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass -Force } catch { Write-Host 'Execution policy is set by group policy. Continuing.' }

function Step($text) { Write-Host ''; Write-Host "== $text" -ForegroundColor Cyan }
function Ok($text) { Write-Host "   $text" -ForegroundColor Green }
function Warn($text) { Write-Host "   $text" -ForegroundColor Yellow }

# 1. Needs an elevated window, because the long path setting is machine wide.
Step 'Checking the window is elevated'
$principal = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    throw 'Open PowerShell with "Run as administrator", signed in as the sync user, and run this again.'
}
Ok "Running as $env:USERDOMAIN\$env:USERNAME"

# 2. Node.js 22 or newer. The scripts read .env with a built-in Node feature that older versions lack.
Step 'Checking Node.js'
function NodeMajor {
    $cmd = Get-Command node -ErrorAction SilentlyContinue
    if (-not $cmd) { return 0 }
    return [int](((& node --version) -replace '^v', '').Split('.')[0])
}
if ((NodeMajor) -lt 22) {
    if ($InstallNode -and (Get-Command winget -ErrorAction SilentlyContinue)) {
        Warn 'Installing Node.js LTS with winget'
        winget install --id OpenJS.NodeJS.LTS -e --accept-package-agreements --accept-source-agreements
        throw 'Node.js was installed. Close this window, open a new elevated one, and run setup.ps1 again so the new PATH is used.'
    }
    throw 'Node.js 22 or newer is required. Install the LTS version from nodejs.org, open a new elevated window, and run setup.ps1 again. Or run with -InstallNode to try winget.'
}
Ok ("Node.js " + (& node --version))

# 3. Folders.
Step "Creating folders under $Root"
$app = Join-Path $Root 'app'
$browsers = Join-Path $Root 'browsers'
$logs = Join-Path $Root 'logs'
foreach ($dir in @($app, $browsers, $logs)) { New-Item -ItemType Directory -Force -Path $dir | Out-Null }
Ok "$app, $browsers, $logs"

# 4. Copy the scripts. Never copy secrets, client files, or state, and never overwrite .env.
Step 'Copying the scripts'
$source = Split-Path -Parent $PSScriptRoot
if ((Resolve-Path $source).Path -ne (Resolve-Path $app).Path) {
    Get-ChildItem -Path $source -File |
        Where-Object { $_.Extension -eq '.mjs' -or $_.Name -in @('package.json', 'package-lock.json', '.env.example') } |
        ForEach-Object { Copy-Item -Path $_.FullName -Destination $app -Force }
    Copy-Item -Path (Join-Path $source 'windows') -Destination $app -Recurse -Force
    Ok "Copied from $source"
} else {
    Ok 'Already running from the install folder'
}

# 5. Dependencies. npm.cmd is used on purpose, because npm.ps1 is blocked by a strict execution policy.
Step 'Installing dependencies'
Push-Location $app
try {
    & npm.cmd ci --no-audit --no-fund
    if ($LASTEXITCODE -ne 0) { throw 'npm ci failed. Read the messages above.' }
} finally { Pop-Location }
Ok 'Dependencies installed'

# 6. Chromium in a shared folder, so the scheduled task finds it.
Step 'Installing the browser (Chromium)'
$env:PLAYWRIGHT_BROWSERS_PATH = $browsers
[Environment]::SetEnvironmentVariable('PLAYWRIGHT_BROWSERS_PATH', $browsers, 'User')
Push-Location $app
try {
    & npx.cmd playwright-core install chromium
    if ($LASTEXITCODE -ne 0) { throw 'The Chromium install failed. Check the network access to the Playwright download host.' }
} finally { Pop-Location }
Ok "Chromium in $browsers"

# 7. Long paths. Data room paths can pass the 260 character Windows limit.
Step 'Turning on long path support'
Set-ItemProperty -Path 'HKLM:\SYSTEM\CurrentControlSet\Control\FileSystem' -Name 'LongPathsEnabled' -Type DWord -Value 1
$probe = Join-Path $Root ('longpath-check\' + ((1..8 | ForEach-Object { 'a' * 40 }) -join '\'))
$test = "const fs=require('fs');const p=process.argv[1];fs.mkdirSync(p,{recursive:true});fs.writeFileSync(p+'\\t.txt','x');process.exit(0)"
& node -e $test $probe
if ($LASTEXITCODE -eq 0) {
    Ok 'A path over 300 characters can be created'
} else {
    Warn 'A path over 300 characters could not be created. Restart the server so the setting applies, then run setup again.'
}
# Node removes the test folder, because Windows PowerShell 5.1 can fail on paths this long.
$cleanup = "require('fs').rmSync(process.argv[1],{recursive:true,force:true})"
& node -e $cleanup (Join-Path $Root 'longpath-check')

# 8. The Ideals password, stored encrypted for this Windows user only. It is never shown or written in clear text.
Step 'Storing the Ideals password'
$secretFile = Join-Path $env:LOCALAPPDATA 'ideals-secret.txt'
$store = $true
if (Test-Path $secretFile) {
    $store = (Read-Host 'A saved password exists. Replace it? (y/N)') -match '^[yY]'
}
if ($store) {
    $secure = Read-Host 'Ideals password' -AsSecureString
    $secure | ConvertFrom-SecureString | Set-Content -Path $secretFile
    Ok "Saved, encrypted for $env:USERNAME on this machine"
} else {
    Ok 'Kept the saved password'
}

# 9. .env with the settings that are not secret. Written without a byte order mark, which Node cannot read.
Step 'Writing .env'
$envFile = Join-Path $app '.env'
if (Test-Path $envFile) {
    Ok '.env already exists, left as it is'
} else {
    $email = Read-Host 'Ideals sign-in email'
    $room = Read-Host 'Room documents URL (https://app.idealsvdr.com/project/.../documents/all)'
    if ($env:OneDriveCommercial) { Warn "OneDrive folder on this machine: $env:OneDriveCommercial" }
    $sync = Read-Host 'Full path of the OneDrive folder for the library (the synced SharePoint library)'
    if ($sync -and -not (Test-Path $sync)) { Warn 'That folder does not exist yet. The script will create it, but files only reach SharePoint if OneDrive syncs that folder.' }
    $text = "IDEALS_USER=$email`r`nIDEALS_PASSWORD=`r`nIDEALS_ROOM_URL=$room`r`nIDEALS_SYNC_DIR=$sync`r`n"
    [IO.File]::WriteAllText($envFile, $text, (New-Object Text.UTF8Encoding $false))
    Ok "Written to $envFile"
}

# 10. The daily task. Runs as this user while they are logged on, because OneDrive needs that session too.
if ($SkipTask) {
    Warn 'Skipped the daily task'
} else {
    Step "Registering the daily task at $RunTime"
    $launcher = Join-Path $app 'windows\run-sync.ps1'
    $action = New-ScheduledTaskAction -Execute 'powershell.exe' `
        -Argument "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$launcher`"" -WorkingDirectory $app
    $trigger = New-ScheduledTaskTrigger -Daily -At ([datetime]$RunTime)
    $settings = New-ScheduledTaskSettingsSet -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Hours 3) `
        -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
    $taskUser = "$env:USERDOMAIN\$env:USERNAME"
    $taskPrincipal = New-ScheduledTaskPrincipal -UserId $taskUser -LogonType Interactive -RunLevel Limited
    Register-ScheduledTask -TaskName 'Ideals data room sync' -Action $action -Trigger $trigger `
        -Settings $settings -Principal $taskPrincipal -Force | Out-Null
    # Registered disabled on purpose. A scheduled run downloads the whole project, so turn it on only after the tests pass.
    Disable-ScheduledTask -TaskName 'Ideals data room sync' | Out-Null
    Ok "Task 'Ideals data room sync' registered for $RunTime daily as $taskUser, and it is DISABLED"
    Warn "Turn it on after the tests pass:  Enable-ScheduledTask -TaskName 'Ideals data room sync'"
}

Write-Host ''
Write-Host 'Setup finished. Do these next, in order:' -ForegroundColor Cyan
Write-Host '  1. Sign the OneDrive sync app in with the client sync account and sync the SharePoint library.'
Write-Host '  2. Check IDEALS_SYNC_DIR in .env points to that synced folder.'
Write-Host "  3. First test, folder 1 only, with a visible window:  $app\windows\run-sync.ps1 -Visible -First"
Write-Host '  4. Watch for a CAPTCHA or 2FA page at sign-in. If one appears, stop and tell the team.'
Write-Host '  5. Test headless on folder 1:  run-sync.ps1 -First'
Write-Host '  6. With team approval, one full-project run:  run-sync.ps1 -Visible'
Write-Host "  7. Then turn the daily task on:  Enable-ScheduledTask -TaskName 'Ideals data room sync'"
