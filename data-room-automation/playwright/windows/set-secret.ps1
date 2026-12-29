# One-time setup on the Windows server. Run it as the same Windows user that runs the scheduled task.
# It asks for the Ideals password (or with -Smtp the mail server password) and stores it encrypted with Windows DPAPI.
# Only this Windows user on this machine can decrypt the file. Nothing is stored in plain text.
# To change the password later, run this script again.
param([switch]$Smtp)

$name = if ($Smtp) { 'ideals-smtp-secret.txt' } else { 'ideals-secret.txt' }
$prompt = if ($Smtp) { 'SMTP password' } else { 'Ideals password' }
$secure = Read-Host $prompt -AsSecureString
$path = Join-Path $env:LOCALAPPDATA $name
$secure | ConvertFrom-SecureString | Set-Content -Path $path
Write-Host "Saved encrypted password to $path"
