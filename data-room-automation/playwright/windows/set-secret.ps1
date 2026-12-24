# One-time setup on the Windows server. Run it as the same Windows user that runs the scheduled task.
# It asks for the Ideals password and stores it encrypted with Windows DPAPI.
# Only this Windows user on this machine can decrypt the file. Nothing is stored in plain text.
# To change the password later, run this script again.
$secure = Read-Host 'Ideals password' -AsSecureString
$path = Join-Path $env:LOCALAPPDATA 'ideals-secret.txt'
$secure | ConvertFrom-SecureString | Set-Content -Path $path
Write-Host "Saved encrypted password to $path"
