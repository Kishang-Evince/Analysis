// Single entry point: download the ZIP, unzip and compare, copy to the sync folder, then write a run log.
// The run log goes into the sync folder (_sync-logs/sync-log.md) so OneDrive uploads it and Glean can read it.
//
// Usage:
//   node run-sync.mjs [--first] [--yes] [--headless] [--skip-download] [--dest=<folder>] [--keep]
// --first          Test mode. Download only the first folder. --first=3 downloads the first three.
// --yes            Do not ask before downloading (for scheduled runs).
// --headless       Hide the browser window.
// --skip-download  Reuse the newest ZIP in downloads/. Handy for testing the later steps.
// Other flags are passed through: --room --profile --out go to the download step, --dest --keep to the copy step.
//
// A failed step stops the run, is written to the log, and the exit code is 1.
// An email goes out after every run that was not cancelled, when SMTP_HOST is set (see notify.mjs).
// The log has file names and counts only. It never has a password or a path on this machine.
// file-inventory.md in the same folder names every file from Ideals with its status, rewritten each run.
import { spawn } from 'node:child_process';
import { existsSync, mkdirSync, readdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { statusOf, writeLookup } from './lookup.mjs';
import { buildMail, redact, sendMail } from './notify.mjs';
import { destProblem, projectName } from './path-rules.mjs';

const here = dirname(fileURLToPath(import.meta.url));
if (existsSync(join(here, '.env'))) process.loadEnvFile(join(here, '.env'));
const args = Object.fromEntries(process.argv.slice(2).map((a) => a.replace(/^--/, '').split('=')));
const startedAt = new Date();
const project = projectName(args.room ?? process.env.IDEALS_ROOM_URL);
if (!project) {
  console.error('No project name. Give --room=<documents page url> or set IDEALS_ROOM_URL.');
  await sendMail(buildMail({ project: 'unknown project', startedAt, run: { failure: { step: 'settings', trace: 'Error: no project name. IDEALS_ROOM_URL is missing or wrong.' } }, seconds: 0 }));
  process.exit(2);
}
const stateDir = join(here, 'state', project);
const downloadDir = resolve(args.out ?? join(here, 'downloads', project));
const MAX_RUNS_IN_LOG = 200;
const MAX_NAMED = 10;
const MAX_GROUPS = 30;

const flags = (keys) => keys.filter((k) => k in args).map((k) => (args[k] === undefined ? `--${k}` : `--${k}=${args[k]}`));

// Run one script. Output is shown live and also kept, so the log can say what happened.
function runStep(name, script, extra = []) {
  return new Promise((done) => {
    const t0 = Date.now();
    let out = '';
    const child = spawn(process.execPath, [join(here, script), ...extra], { cwd: here, stdio: ['inherit', 'pipe', 'pipe'] });
    child.stdout.on('data', (d) => { process.stdout.write(d); out += d; });
    child.stderr.on('data', (d) => { process.stderr.write(d); out += d; });
    child.on('close', (code) => { log += `\n===== ${name} (exit ${code}) =====\n${out}`; done({ name, code, seconds: Math.round((Date.now() - t0) / 1000), out }); });
  });
}

const jsonLines = (p) => (existsSync(p) ? readFileSync(p, 'utf8').split('\n').filter(Boolean) : []);
const mb = (bytes) => `${(bytes / 1024 / 1024).toFixed(1)} MB`;
const tail = (text) => redact(text).trim().split('\n').slice(-4).join(' / ').slice(0, 400);

let log = ''; // output of every step, attached to the mail when the run fails
const run = { session: 'not used', download: 'skipped', report: null, sync: null, failure: null, seconds: {} };

async function steps() {
  if (!('skip-download' in args)) {
    const logPath = join(downloadDir, 'run-log.jsonl');
    const before = jsonLines(logPath).length;
    const r = await runStep('download', 'm1-login-to-project.mjs', ['--download', ...flags(['headless', 'yes', 'first', 'profile', 'room', 'out'])]);
    run.seconds.download = r.seconds;
    run.session = r.out.includes('Saved session still valid') ? 'reused' : r.out.includes('Sign-in page reached') ? 'new sign-in' : 'unknown';
    if (r.code !== 0) return (run.failure = { step: 'download', detail: tail(r.out), trace: r.out });
    const lines = jsonLines(logPath);
    if (lines.length === before) return (run.failure = { step: 'download', cancelled: true, detail: 'Download was cancelled by the person running it, no file was saved.' });
    const last = JSON.parse(lines.at(-1));
    run.download = `${mb(last.bytes)} ZIP, ${last.selected}`;
  }

  const c = await runStep('compare', 'm4-compare.mjs', flags(['room']));
  run.seconds.compare = c.seconds;
  if (c.code !== 0) return (run.failure = { step: 'compare', detail: tail(c.out), trace: c.out });
  const newest = readdirSync(stateDir).filter((f) => f.startsWith('report-')).sort().at(-1);
  run.report = JSON.parse(readFileSync(join(stateDir, newest), 'utf8'));

  const s = await runStep('copy', 'm5-sync.mjs', flags(['room', 'dest', 'keep']));
  run.seconds.copy = s.seconds;
  const resultPath = join(stateDir, 'sync-result.json');
  const result = existsSync(resultPath) ? JSON.parse(readFileSync(resultPath, 'utf8')) : null;
  if (result && new Date(result.at) >= startedAt) run.sync = result;
  if (s.code !== 0) return (run.failure = { step: 'copy', detail: run.sync?.failed?.join(', ') || tail(s.out), trace: s.out });
}

// A few files are listed by name. A larger set is grouped by its top folder under Documents, with a count.
const list = (title, items) => {
  if (!items?.length) return [];
  if (items.length <= MAX_NAMED) return [`- ${title}:`, ...items.map((p) => `  - ${p}`)];
  const groups = new Map();
  for (const p of items) {
    const folder = p.split('/')[1] ?? p;
    groups.set(folder, (groups.get(folder) ?? 0) + 1);
  }
  const shown = [...groups].slice(0, MAX_GROUPS).map(([folder, n]) => `  - ${folder}: ${n} files`);
  if (groups.size > MAX_GROUPS) shown.push(`  - and ${groups.size - MAX_GROUPS} more folders`);
  return [`- ${title}: ${items.length} files in ${groups.size} ${groups.size === 1 ? 'folder' : 'folders'}`, ...shown];
};

// One detail file per run that changed something. It lists every path in full, so a person or Glean can diagnose.
const stamp = startedAt.toISOString().slice(0, 16).replace('T', ' ').replace(':', '');
const detailName = `${stamp} UTC.md`;
// Files the unzip step skipped because Windows or SharePoint would reject the name or length, each with its reason.
const skippedText = () => (run.report?.Skipped ?? []).map((s) => `${s.path} (${s.reason})`);
const SKIPPED_TITLE = 'Skipped, name or length not allowed in Windows or SharePoint';
const hasDetail = () => Boolean(run.report && (run.report.New.length || run.report.Changed.length || run.report.Removed.length || skippedText().length)) || Boolean(run.sync?.failed?.length);

function detail() {
  const rep = run.report ?? { New: [], Changed: [], Removed: [] };
  const block = (title, items) => (items?.length ? [`## ${title} (${items.length})`, ...items.map((p) => `- ${p}`), ''] : []);
  return [
    `# ${project}: sync run ${stamp} UTC, all file paths`,
    '',
    `Project: ${project}. Paths are relative to the ${project} folder. Result: ${run.failure ? (run.failure.cancelled ? 'CANCELLED' : 'FAILED') : 'OK'}.`,
    '',
    ...block('Failed to copy, with reason', run.sync?.failed),
    ...block('New files', rep.New),
    ...block('Changed files', rep.Changed),
    ...block('Removed in Ideals, kept in this library', rep.Removed),
    ...block(SKIPPED_TITLE, skippedText()),
  ].join('\n');
}

// One inventory file, rewritten every run, naming every file from Ideals and whether it is in this library.
// It is the answer to "is file X synced" for a person or Glean, even on runs that changed nothing.
const kb = (bytes) => (bytes >= 1024 * 1024 ? `${(bytes / 1024 / 1024).toFixed(1)} MB` : `${Math.max(1, Math.round(bytes / 1024))} KB`);
function inventory(dest) {
  const manifestPath = join(stateDir, 'manifest.json');
  if (!existsSync(manifestPath)) return null;
  const files = JSON.parse(readFileSync(manifestPath, 'utf8')).files ?? {};
  const rows = Object.entries(files).sort(([a], [b]) => a.localeCompare(b)).map(([p, r]) => ({ p, r, s: statusOf(r, dest) }));
  const count = (s) => rows.filter((x) => x.s === s).length;
  const esc = (t) => t.replaceAll('|', '\\|');
  const lines = [
    `# ${project}: data room file inventory`,
    '',
    `Project: ${project}. Rewritten after every sync run. Last run: ${startedAt.toISOString().slice(0, 16).replace('T', ' ')} UTC. Paths are relative to the ${project} folder.`,
    '',
    `${rows.length} files known from Ideals. Synced ${count('Synced')}, not yet copied ${count('Not yet copied')}, removed in Ideals and kept here ${count('Removed in Ideals, kept in this library')}.`,
    '',
    '| File | Size | Status | Revision | Last synced (UTC) |',
    '|---|---|---|---|---|',
    ...rows.map(({ p, r, s }) => `| ${esc(p)} | ${kb(r.size)} | ${s} | ${r.revision} | ${r.last_synced ? r.last_synced.slice(0, 16).replace('T', ' ') : 'never'} |`),
  ];
  const skipped = skippedText();
  if (skipped.length) lines.push('', `## ${SKIPPED_TITLE} (${skipped.length}, from the last run)`, ...skipped.map((t) => `- ${t}`));
  return lines.join('\n') + '\n';
}

function section() {
  const when = `${startedAt.toISOString().slice(0, 16).replace('T', ' ')} UTC`;
  const total = Math.round((Date.now() - startedAt.getTime()) / 1000);
  const rep = run.report;
  const lines = [`## ${when}: ${run.failure ? (run.failure.cancelled ? 'CANCELLED' : 'FAILED') : 'OK'}`];
  if (run.failure) lines.push(`- Failed step: ${run.failure.step}`, `- Detail: ${run.failure.detail}`);
  lines.push(`- Ideals sign-in: ${run.session}`, `- Download: ${run.download}`);
  if (rep) {
    lines.push(`- Files in the ZIP: ${rep.New.length + rep.Changed.length + rep.Unchanged.length}. New ${rep.New.length}, changed ${rep.Changed.length}, unchanged ${rep.Unchanged.length}, removed in Ideals ${rep.Removed.length}`);
  }
  if (run.sync) lines.push(`- Copied to this library: ${run.sync.copied} of ${run.sync.toCopy}, failed ${run.sync.failed.length}`);
  lines.push(`- Duration: ${total} seconds`);
  lines.push('- Every file and its sync status: file-inventory.md');
  if (hasDetail()) lines.push(`- Full list of file paths: runs/${detailName}`);
  if (rep) lines.push(...list('New files', rep.New), ...list('Changed files', rep.Changed), ...list('Removed in Ideals, kept in this library', rep.Removed), ...list(SKIPPED_TITLE, skippedText()));
  return lines.join('\n');
}

function writeLog(dest) {
  const dir = join(dest, '_sync-logs');
  mkdirSync(dir, { recursive: true });
  const file = join(dir, 'sync-log.md');
  if (hasDetail()) {
    mkdirSync(join(dir, 'runs'), { recursive: true });
    writeFileSync(join(dir, 'runs', detailName), detail() + '\n');
  }
  const inv = inventory(dest);
  if (inv) writeFileSync(join(dir, 'file-inventory.md'), inv);
  const header = `# ${project}: data room sync log\n\nProject: ${project}. Written automatically after every run, newest run first. It lists what was downloaded from the Ideals data room, what changed, and what was copied into the ${project} folder. Times are UTC.\n\n`;
  const old = existsSync(file) ? readFileSync(file, 'utf8') : '';
  const body = old.includes('\n## ') ? old.slice(old.indexOf('## ')) : '';
  const runs = body ? body.split(/\n(?=## )/).map((r) => r.trim()) : [];
  runs.unshift(section());
  writeFileSync(file, header + runs.slice(0, MAX_RUNS_IN_LOG).join('\n\n') + '\n');
  return file;
}

const notify = () => sendMail(buildMail({ project, startedAt, run, seconds: Math.round((Date.now() - startedAt.getTime()) / 1000), log: run.failure?.trace && !log.includes(run.failure.trace) ? `${log}\n${run.failure.trace}` : log }));

try {
  await steps();
} catch (err) {
  console.error(err.message);
  run.failure = { step: 'sync script', detail: tail(err.message), trace: err.stack };
}
const destSetting = run.sync?.dest ?? join(args.dest ?? (process.env.IDEALS_SYNC_DIR || join(here, 'sync-folder')), project);
const badDest = destProblem(destSetting);
if (badDest) {
  // Do not write the run log into a folder that cannot be right.
  console.error(`Run log not written. Destination not allowed: ${badDest}`);
  run.failure ??= { step: 'destination folder', trace: `Error: destination not allowed: ${badDest}` };
  await notify();
  process.exit(2);
}
const dest = resolve(destSetting);
try {
  console.log('Run log written:', writeLog(dest));
} catch (err) {
  console.error('Could not write the run log:', err.message);
}
// The lookup files for Glean. A cancelled run changed nothing, so it leaves them as they are.
if (!run.failure?.cancelled) {
  const base = process.env.IDEALS_LIBRARY_URL;
  if (!base) console.warn('WARNING: IDEALS_LIBRARY_URL is not set, so the lookup files have no links.');
  try {
    writeLookup({ project, dest, syncRoot: dirname(dest), stateRoot: join(here, 'state'), base, report: run.report, failed: run.sync?.failed, failure: run.failure, startedAt });
    console.log('Lookup files written:', join(dest, '_index'));
  } catch (err) {
    // A bad library address or a locked file must show as a failed run, or Glean keeps old lists unnoticed.
    console.error('Could not write the lookup files:', err.message);
    process.exitCode = 1;
    run.failure ??= { step: 'lookup files', trace: err.stack };
  }
}
console.log(run.failure ? `Run FAILED at step: ${run.failure.step}` : 'Run OK');
if (!run.failure?.cancelled) await notify();
process.exit(run.failure ? 1 : 0);
