@echo off
rem Starts install.ps1 with the execution policy relaxed for this one run, so an unsigned script is not refused.
rem Open this from a Command Prompt or PowerShell window that was started with "Run as administrator".
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0install.ps1" %*
exit /b %ERRORLEVEL%
