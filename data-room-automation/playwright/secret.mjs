import { execFileSync } from 'node:child_process';

// .env first (testing). Then the Windows DPAPI file in %LOCALAPPDATA% (production). Never logged.
export function getSecret(envName, fileName) {
  if (process.env[envName]) return process.env[envName];
  if (process.platform === 'win32') {
    const script =
      `$s = Get-Content (Join-Path $env:LOCALAPPDATA '${fileName}') | ConvertTo-SecureString;` +
      '[Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($s))';
    return execFileSync('powershell', ['-NoProfile', '-Command', script], { encoding: 'utf8' }).trim();
  }
  throw new Error(`No password found. Set ${envName} in .env.`);
}
