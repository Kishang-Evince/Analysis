@echo off
rem Starts run-sync.ps1 without changing the Windows policy for the whole machine.
rem Each time, it removes the "downloaded from the internet" mark from this app folder, then runs the launcher.
rem Use it in place of run-sync.ps1, with the same switches:  run-sync.cmd -Visible -Folders 3
powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "Get-ChildItem -LiteralPath '%~dp0..' -Recurse -File | Unblock-File -ErrorAction SilentlyContinue"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0run-sync.ps1" %*
exit /b %ERRORLEVEL%
