// Attended download of one Ideals room as a ZIP.
// You sign in and enter the 2FA code in the browser window. This script never sees or stores credentials.
// Usage:
//   node download-room.mjs --room=<documents page url> [--out=./downloads] [--profile=<dir>] [--inspect]
// --inspect prints the page controls and clicks nothing. Use it to tune SELECTORS.
import { chromium } from 'playwright-core';
import { createHash } from 'node:crypto';
import { createReadStream, mkdirSync, appendFileSync, statSync } from 'node:fs';
import { homedir } from 'node:os';
import { join, resolve } from 'node:path';
import { createInterface } from 'node:readline/promises';

const args = Object.fromEntries(process.argv.slice(2).map((a) => a.replace(/^--/, '').split('=')));
const roomUrl = args.room;
if (!roomUrl) {
  console.error('Missing --room=<documents page url>');
  process.exit(2);
}
const outDir = resolve(args.out ?? './downloads');
// Profile keeps the signed-in session. It lives outside the repo. Treat it like a password.
const profileDir = resolve(args.profile ?? join(homedir(), '.cache', 'ideals-pw-profile'));
const inspectOnly = 'inspect' in args;

// Tune these after --inspect. Role and name based, never pixel based.
// From the user's screenshot, 2026-12-23, at 1440x900. Below about 600px wide the app shows a mobile layout.
// Flow: hover the Index header, tick the select-all box that appears, open the "..." menu, Download as, Original.
// Not verified: the exact class names. Run --inspect after selecting all if any step times out.
const SELECTORS = {
  indexHeader: (page) => page.getByText('Index', { exact: true }).first(),
  selectAll: (page) => page.locator('.ideals-checkbox').first(),
  selectedCount: (page) => page.getByText(/Selected:\s*\d+/),
  moreMenu: (page) => page.getByRole('button', { name: /more menu/i }),
  downloadAs: (page) => page.getByText(/Download as/i),
  original: (page) => page.getByText('Original', { exact: true }),
};

const SIGN_IN_TIMEOUT = 10 * 60_000;
const DOWNLOAD_TIMEOUT = 30 * 60_000;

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

mkdirSync(outDir, { recursive: true });
const context = await chromium.launchPersistentContext(profileDir, {
  headless: false,
  acceptDownloads: true,
  viewport: { width: 1440, height: 900 },
});
const page = context.pages()[0] ?? (await context.newPage());

try {
  await page.goto(roomUrl);
  const onApp = (u) => u.host === 'app.idealsvdr.com';
  if (!onApp(new URL(page.url()))) {
    console.log('Sign in and enter your 2FA code in the browser window. Waiting up to 10 minutes.');
    await page.waitForURL(onApp, { timeout: SIGN_IN_TIMEOUT });
  }
  await page.goto(roomUrl);
  await page.waitForLoadState('networkidle');

  if (inspectOnly) {
    const found = await page.evaluate(() => {
      const label = (e) => ({ text: (e.innerText || '').trim().slice(0, 40), aria: e.getAttribute('aria-label'), role: e.getAttribute('role') });
      return {
        url: location.href,
        buttons: [...document.querySelectorAll('button,[role=button]')].map(label).filter((b) => b.text || b.aria),
        checkboxes: [...document.querySelectorAll('input[type=checkbox],[role=checkbox]')].slice(0, 5).map(label),
      };
    });
    console.log(JSON.stringify(found, null, 2));
    process.exit(0);
  }

  await SELECTORS.indexHeader(page).hover();
  await SELECTORS.selectAll(page).click();
  await SELECTORS.selectedCount(page).waitFor();
  const selected = await SELECTORS.selectedCount(page).innerText();
  if (!(await confirm(`${selected} in ${page.url()}. Download all as Original?`))) {
    console.log('Cancelled. Nothing downloaded.');
    process.exit(0);
  }
  await SELECTORS.moreMenu(page).click();
  await SELECTORS.downloadAs(page).hover();
  const [download] = await Promise.all([
    page.waitForEvent('download', { timeout: DOWNLOAD_TIMEOUT }),
    SELECTORS.original(page).click(),
  ]);
  const stamp = new Date().toISOString().replace(/[:.]/g, '-');
  const target = join(outDir, `${stamp}-${download.suggestedFilename()}`);
  await download.saveAs(target);
  const entry = { at: new Date().toISOString(), room: page.url(), file: target, bytes: statSync(target).size, sha256: await sha256(target) };
  appendFileSync(join(outDir, 'run-log.jsonl'), JSON.stringify(entry) + '\n');
  console.log('Saved', entry);
} finally {
  await context.close();
}
