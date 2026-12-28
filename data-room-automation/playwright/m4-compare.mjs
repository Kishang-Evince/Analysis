// Milestone 4: unzip the newest downloaded ZIP and find what changed since the last run.
// Each file is labelled New, Changed, Unchanged or Removed by comparing its sha256 with state/manifest.json.
// Removed files are only flagged. Nothing is deleted anywhere.
//
// Usage:
//   node m4-compare.mjs [--zip=<path>] [--dry]
// --zip   ZIP to use. Default: the newest .zip in downloads/.
// --dry   Show the result without saving the manifest.
//
// Unzipped files go to staging/<run>/ for the copy step (M5) to pick up.
// A test ZIP with one folder marks every other file in the manifest as Removed. Use a full ZIP in production.
import AdmZip from 'adm-zip';
import { createHash } from 'node:crypto';
import { existsSync, mkdirSync, readdirSync, readFileSync, statSync, writeFileSync } from 'node:fs';
import { dirname, join, resolve, sep } from 'node:path';
import { fileURLToPath } from 'node:url';
import { pathProblem, projectName } from './path-rules.mjs';

const here = dirname(fileURLToPath(import.meta.url));
if (existsSync(join(here, '.env'))) process.loadEnvFile(join(here, '.env'));
const args = Object.fromEntries(process.argv.slice(2).map((a) => a.replace(/^--/, '').split('=')));
const dry = 'dry' in args;
const project = projectName(args.room ?? process.env.IDEALS_ROOM_URL);
if (!project) {
  console.error('No project name. Give --room=<documents page url> or set IDEALS_ROOM_URL.');
  process.exit(2);
}
const downloads = join(here, 'downloads', project);
const stateDir = join(here, 'state', project);
const manifestPath = join(stateDir, 'manifest.json');

function newestZip() {
  const zips = readdirSync(downloads)
    .filter((f) => f.toLowerCase().endsWith('.zip'))
    .map((f) => ({ f, t: statSync(join(downloads, f)).mtimeMs }))
    .sort((a, b) => b.t - a.t);
  if (!zips.length) throw new Error('No ZIP in downloads/. Run the download step first.');
  return join(downloads, zips[0].f);
}

const zipPath = resolve(args.zip ?? newestZip());
const runId = new Date().toISOString().replace(/[:.]/g, '-');
const outDir = resolve(join(here, 'staging', project, runId));
mkdirSync(outDir, { recursive: true });

// Unzip one entry at a time. Refuse any path that would land outside the staging folder.
// A path that Windows or SharePoint would reject is skipped and reported, so one bad name never stops the run.
const found = new Map();
const skipped = [];
for (const entry of new AdmZip(zipPath).getEntries()) {
  if (entry.isDirectory) continue;
  const target = resolve(outDir, entry.entryName);
  if (!target.startsWith(outDir + sep)) throw new Error(`Unsafe path in ZIP: ${entry.entryName}`);
  // The project folder counts toward the SharePoint length limit.
  const problem = pathProblem(`${project}/${entry.entryName}`);
  if (problem) {
    skipped.push({ path: entry.entryName, reason: problem });
    continue;
  }
  const data = entry.getData();
  mkdirSync(dirname(target), { recursive: true });
  writeFileSync(target, data);
  found.set(entry.entryName, { size: data.length, sha256: createHash('sha256').update(data).digest('hex') });
}

const manifest = existsSync(manifestPath) ? JSON.parse(readFileSync(manifestPath, 'utf8')) : { files: {} };
const report = { run: runId, zip: zipPath, New: [], Changed: [], Unchanged: [], Removed: [], Skipped: skipped };

for (const [path, now] of found) {
  const prev = manifest.files[path];
  let label;
  if (!prev || prev.status === 'removed') label = 'New';
  else label = prev.sha256 === now.sha256 ? 'Unchanged' : 'Changed';
  report[label].push(path);
  manifest.files[path] = {
    ...prev, // keeps fields the copy step saved, such as synced_sha256 and synced_dest
    size: now.size,
    sha256: now.sha256,
    prev_sha256: label === 'Changed' ? prev.sha256 : (prev?.prev_sha256 ?? null),
    revision: label === 'Changed' ? prev.revision + 1 : (prev?.revision ?? 1),
    status: 'present',
    last_seen_run: runId,
    last_synced: prev?.last_synced ?? null,
  };
}
for (const [path, rec] of Object.entries(manifest.files)) {
  if (found.has(path) || rec.status === 'removed') continue;
  rec.status = 'removed';
  report.Removed.push(path);
}

if (!dry) {
  mkdirSync(stateDir, { recursive: true });
  writeFileSync(manifestPath, JSON.stringify(manifest, null, 2));
  writeFileSync(join(stateDir, `report-${runId}.json`), JSON.stringify(report, null, 2));
}

console.log('ZIP:', zipPath);
console.log('Unzipped to:', outDir);
for (const k of ['New', 'Changed', 'Unchanged', 'Removed', 'Skipped']) console.log(`${k}: ${report[k].length}`);
for (const k of ['New', 'Changed', 'Removed']) for (const p of report[k].slice(0, 10)) console.log(`  ${k}: ${p}`);
for (const s of skipped.slice(0, 10)) console.log(`  Skipped: ${s.path} (${s.reason})`);
console.log(dry ? 'Dry run: manifest not saved.' : `Manifest saved: ${manifestPath}`);
