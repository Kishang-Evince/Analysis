// Milestone 1: open the Ideals sign-in, then go to the project Documents page.
// Done when the Documents page shows the "Index" header. A screenshot is saved as proof.
// Without --download it downloads nothing.
//
// Milestone 3 (--download): select all, open "...", Download as, Original, and save the ZIP.
// It asks y/N in the terminal first. --yes skips that question for scheduled runs.
// --first ticks only the first row, for small test downloads.
// The ZIP name, size and sha256 are appended to downloads/run-log.jsonl.
//
// Usage:
//   node m1-login-to-project.mjs --room=<documents page url> [--download] [--yes] [--headless] [--profile=<dir>] [--out=./downloads]
// Settings can also come from a .env file next to this script:
//   IDEALS_USER=<sign-in email>
//   IDEALS_ROOM_URL=<documents page url>
//
// Password: read from IDEALS_PASSWORD in .env (testing), or on Windows from the encrypted secret file
// that windows/set-secret.ps1 creates (production). If the password field never appears (for example
// a 2FA page) a headed run waits for you to finish in the window, and a headless run fails.
import { chromium } from 'playwright-core';
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { appendFileSync, createReadStream, existsSync, mkdirSync, statSync } from 'node:fs';
import { createInterface } from 'node:readline/promises';
import { homedir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { projectName } from './path-rules.mjs';

// Task Scheduler starts with another working folder, so find .env and downloads next to this file.
const here = dirname(fileURLToPath(import.meta.url));
if (existsSync(join(here, '.env'))) process.loadEnvFile(join(here, '.env'));

const args = Object.fromEntries(process.argv.slice(2).map((a) => a.replace(/^--/, '').split('=')));
const roomUrl = args.room ?? process.env.IDEALS_ROOM_URL;
const user = process.env.IDEALS_USER;
const headless = 'headless' in args;
const project = projectName(roomUrl);
const outDir = resolve(args.out ?? join(here, 'downloads', project ?? ''));
// The profile keeps the signed-in session. It lives outside the repo. Treat it like a password.
// Ubuntu (test): ~/.cache. Windows (production): %LOCALAPPDATA%, which a scheduled task can write to.
const defaultProfile =
  process.platform === 'win32'
    ? join(process.env.LOCALAPPDATA ?? homedir(), 'ideals-pw-profile')
    : join(homedir(), '.cache', 'ideals-pw-profile');
const profileDir = resolve(args.profile ?? defaultProfile);

if (!roomUrl) {
  console.error('Missing --room=<documents page url> or IDEALS_ROOM_URL');
  process.exit(2);
}
if (!project) {
  console.error('No project name in the room address. Use the Documents page address, /project/<number>/<name>/documents/all');
  process.exit(2);
}

const SIGN_IN_TIMEOUT = 10 * 60_000;
const DOWNLOAD_TIMEOUT = 30 * 60_000;
// Pages load at the speed of the network, so after every route change wait for the network to go quiet
// and then pause a fixed time. Raise IDEALS_SETTLE_MS (milliseconds) on a slow connection.
const SETTLE_MS = Number(process.env.IDEALS_SETTLE_MS ?? 3000);
async function settle(page) {
  await page.waitForLoadState('networkidle').catch(() => {});
  await page.waitForTimeout(SETTLE_MS);
}

async function sha256(path) {
  const h = createHash('sha256');
  for await (const chunk of createReadStream(path)) h.update(chunk);
  return h.digest('hex');
}

async function confirm(question) {
  const rl = createInterface({ input: process.stdin, output: process.stdout });
  const answer = await rl.question(`${question} (y/N) `);
  rl.close();
  return answer.trim().toLowerCase() === 'y';
}

// Selectors come from a screenshot and are not verified on a live run. Role and name based, not pixel based.
// Not verified: whether select-all with nothing opened covers every folder and subfolder in one ZIP.
async function downloadAll(page) {
  await settle(page);
  if ('first' in args) {
    // Testing: tick only the first row. The first checkbox on the page is the select-all box, so the first row is the second.
    // Row checkboxes are visibility:hidden until the row is hovered, but they keep their box, so hover that box.
    const rowBox = page.locator('.ideals-checkbox').nth(1);
    const box = await rowBox.boundingBox();
    if (!box) throw new Error('First row checkbox has no box on the page');
    // In a headed window the real mouse pointer can cancel the row hover, so do not wait for it to stay visible.
    // force:true skips the visible check. The click still moves the mouse onto the box first, which shows it.
    await rowBox.click({ force: true });
  } else {
    await page.getByText('Index', { exact: true }).first().hover();
    await page.locator('.ideals-checkbox').first().click();
  }
  const count = page.getByText(/Selected:\s*\d+/);
  await count.waitFor({ timeout: 30_000 });
  const selected = (await count.innerText()).trim();
  console.log(selected);
  if (!('yes' in args) && !(await confirm(`${selected}. Download all as Original?`))) {
    console.log('Cancelled. Nothing downloaded.');
    return;
  }
  await page.getByRole('button', { name: /more menu/i }).click();
  await page.getByText(/Download as/i).hover();
  // Start listening before the click, so a fast download is not missed.
  const downloadReady = page.waitForEvent('download', { timeout: DOWNLOAD_TIMEOUT });
  await page.getByText('Original', { exact: true }).click();
  // Windows only, and not every time: the site sometimes asks about paths over 260 characters first.
  // Wait for whichever comes first. If the dialog shows, keep the original names (never truncate) and confirm.
  // If no dialog shows, the download starts by itself.
  // Poll until the download starts or the dialog shows. With select-all the dialog can take longer than a few seconds.
  let downloaded = false;
  downloadReady.then(() => { downloaded = true; }, () => {});
  const deadline = Date.now() + DOWNLOAD_TIMEOUT;
  const longPaths = page.getByText('Long paths', { exact: true });
  let handled = false;
  while (!downloaded && Date.now() < deadline) {
    if (!handled && (await longPaths.isVisible().catch(() => false))) {
      console.log('Long paths dialog: choosing Keep original names');
      await page.getByText('Keep original names', { exact: true }).click();
      await page.getByRole('button', { name: 'Confirm', exact: true }).click();
      handled = true;
    }
    await page.waitForTimeout(1_000);
  }
  if (!handled) console.log('No Long paths dialog: download started directly');
  const download = await downloadReady;
  const stamp = new Date().toISOString().replace(/[:.]/g, '-');
  const target = join(outDir, `${stamp}-${download.suggestedFilename()}`);
  await download.saveAs(target);
  const entry = { at: new Date().toISOString(), room: page.url(), selected, file: target, bytes: statSync(target).size, sha256: await sha256(target) };
  appendFileSync(join(outDir, 'run-log.jsonl'), JSON.stringify(entry) + '\n');
  console.log('M3 done. Saved:', entry);
}
const onApp = (u) => u.host === 'app.idealsvdr.com';

// .env first (testing). Then the Windows DPAPI secret file (production). Never logged.
function getPassword() {
  if (process.env.IDEALS_PASSWORD) return process.env.IDEALS_PASSWORD;
  if (process.platform === 'win32') {
    const script =
      "$s = Get-Content (Join-Path $env:LOCALAPPDATA 'ideals-secret.txt') | ConvertTo-SecureString;" +
      '[Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($s))';
    return execFileSync('powershell', ['-NoProfile', '-Command', script], { encoding: 'utf8' }).trim();
  }
  throw new Error('No password found. Set IDEALS_PASSWORD in .env.');
}

// Not verified: the password page's markup. It assumes one password input and that Enter submits.
async function enterPassword(page) {
  const field = page.locator('input[type=password]');
  try {
    await field.waitFor({ timeout: 20_000 });
  } catch {
    if (headless) throw new Error('Password field not found. Sign in headed once, or check the page.');
    console.log('No password field found. Finish signing in (password, 2FA) in the window. Waiting up to 10 minutes.');
    return;
  }
  await field.fill(getPassword());
  await field.press('Enter');
}

async function signIn(page) {
  if (!user) throw new Error('IDEALS_USER is not set in .env');
  // getByPlaceholder also matches the <ideals-input> wrapper, so use the textbox role.
  await page.getByRole('textbox', { name: /email/i }).fill(user);
  await page.getByRole('button', { name: 'Continue' }).click();
  await settle(page);
  await enterPassword(page);
  await page.waitForURL(onApp, { timeout: SIGN_IN_TIMEOUT });
  await settle(page);
}

mkdirSync(outDir, { recursive: true });
const context = await chromium.launchPersistentContext(profileDir, {
  headless,
  viewport: { width: 1440, height: 900 },
});
const page = context.pages()[0] ?? (await context.newPage());

try {
  const indexHeader = page.getByText('Index', { exact: true }).first();
  await page.goto(roomUrl);
  await settle(page);
  // The app page loads first and redirects to sign-in a moment later, so wait for whichever comes first.
  const landed = await Promise.race([
    indexHeader.waitFor({ timeout: 30_000 }).then(() => 'project', () => null),
    page.waitForURL((u) => u.host === 'auth.idealsvdr.com', { timeout: 30_000 }).then(() => 'login', () => null),
  ]);
  if (landed === 'login') {
    console.log('Sign-in page reached:', new URL(page.url()).host);
    await signIn(page);
    await page.goto(roomUrl);
    await settle(page);
  } else if (landed === 'project') {
    console.log('Saved session still valid, no sign-in needed.');
  }
  await indexHeader.waitFor({ timeout: 60_000 });
  const shot = join(outDir, 'm1-project.png');
  await page.screenshot({ path: shot });
  console.log('M1 done. On project page:', page.url());
  console.log('Screenshot:', shot);
  if ('download' in args) await downloadAll(page);
} catch (err) {
  const shot = join(outDir, 'm1-failure.png');
  await page.screenshot({ path: shot }).catch(() => {});
  console.error('M1 failed:', err.message);
  console.error('Screenshot:', shot);
  process.exitCode = 1;
} finally {
  await context.close();
}
