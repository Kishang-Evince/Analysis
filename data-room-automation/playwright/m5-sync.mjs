// Milestone 5: copy New and Changed files into the sync folder.
// In production the folder is the one the OneDrive sync app uploads to SharePoint (Windows or macOS only).
// On Ubuntu any local test folder works.
//
// Usage:
//   node m5-sync.mjs [--dest=<folder>] [--keep] [--dry]
// --dest  Sync folder. Default: IDEALS_SYNC_DIR from .env.
// --keep  Keep the staging folders after copying.
// --dry   List what would be copied. Copies nothing and saves nothing.
//
// A file is copied when its manifest record is present and synced_sha256 differs from sha256,
// or when synced_dest is not the current destination (so a new folder gets a full copy).
// That makes a failed copy retry on the next run. A file is marked synced only after the copy re-hashes
// to the manifest value. Removed files are listed and never deleted. Files already in the folder
// that the manifest does not know are left alone.
// The folder tree is kept as in the ZIP, including the top "Documents" folder.
import { createHash } from 'node:crypto';
import { copyFileSync, existsSync, mkdirSync, readdirSync, readFileSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { dirname, join, resolve, sep } from 'node:path';
import { fileURLToPath } from 'node:url';
import { destProblem, projectName } from './path-rules.mjs';

const here = dirname(fileURLToPath(import.meta.url));
if (existsSync(join(here, '.env'))) process.loadEnvFile(join(here, '.env'));
const args = Object.fromEntries(process.argv.slice(2).map((a) => a.replace(/^--/, '').split('=')));
const dry = 'dry' in args;

// Fallbacks: no folder setting means a new sync-folder next to this script. A missing folder is created.
let destArg = args.dest ?? process.env.IDEALS_SYNC_DIR;
if (!destArg) {
  destArg = join(here, 'sync-folder');
  console.warn(`WARNING: no --dest and no IDEALS_SYNC_DIR. Using ${destArg}. On the server this is NOT the OneDrive folder.`);
}
const badDest = destProblem(destArg);
if (badDest) {
  console.error(`Destination not allowed: ${badDest}`);
  process.exit(2);
}
const project = projectName(args.room ?? process.env.IDEALS_ROOM_URL);
if (!project) {
  console.error('No project name. Give --room=<documents page url> or set IDEALS_ROOM_URL.');
  process.exit(2);
}
// Each project gets its own folder inside the sync folder.
const dest = resolve(destArg, project);
if (existsSync(dest) && !statSync(dest).isDirectory()) {
  console.error(`Destination exists but is not a folder: ${dest}`);
  process.exit(2);
}
if (!dry && !existsSync(dest)) {
  mkdirSync(dest, { recursive: true });
  console.log(`Destination folder did not exist. Created: ${dest}`);
}
const stagingRoot = join(here, 'staging', project);
const stateDir = join(here, 'state', project);
const manifestPath = join(stateDir, 'manifest.json');
if (!existsSync(manifestPath)) {
  console.error('No manifest. Run the compare step (npm run m4) first.');
  process.exit(2);
}
const manifest = JSON.parse(readFileSync(manifestPath, 'utf8'));
const sha256 = (p) => createHash('sha256').update(readFileSync(p)).digest('hex');
// A file also needs a copy when the destination folder changed since it was last synced.
const needsCopy = (rec) => rec.status === 'present' && (rec.synced_sha256 !== rec.sha256 || rec.synced_dest !== dest);

const todo = Object.entries(manifest.files).filter(([, rec]) => needsCopy(rec));
const removed = Object.entries(manifest.files).filter(([, rec]) => rec.status === 'removed');
const failed = [];
let copied = 0;

for (const [path, rec] of todo) {
  const src = resolve(stagingRoot, rec.last_seen_run, path);
  const dst = resolve(dest, path);
  if (!dst.startsWith(dest + sep)) throw new Error(`Unsafe path: ${path}`);
  if (dry) {
    console.log('  would copy:', path);
    continue;
  }
  if (!existsSync(src)) {
    failed.push(`${path} (staging copy missing, run npm run m4 first)`);
    continue;
  }
  mkdirSync(dirname(dst), { recursive: true });
  copyFileSync(src, dst);
  if (sha256(dst) !== rec.sha256) {
    failed.push(`${path} (hash mismatch after copy)`);
    continue;
  }
  rec.synced_sha256 = rec.sha256;
  rec.synced_dest = dest;
  rec.last_synced = new Date().toISOString();
  copied++;
}

if (!dry) {
  writeFileSync(manifestPath, JSON.stringify(manifest, null, 2));
  // Drop staging folders that no file still needs. Only folders inside staging/ are touched.
  if (!('keep' in args) && existsSync(stagingRoot)) {
    for (const dir of readdirSync(stagingRoot)) {
      const stillNeeded = Object.values(manifest.files).some((r) => r.last_seen_run === dir && needsCopy(r));
      if (!stillNeeded) rmSync(join(stagingRoot, dir), { recursive: true, force: true });
    }
  }
}

// The entry point script reads this to write the run log.
if (!dry) {
  const result = { at: new Date().toISOString(), dest, toCopy: todo.length, copied, failed, removed: removed.map(([p]) => p) };
  writeFileSync(join(stateDir, 'sync-result.json'), JSON.stringify(result, null, 2));
}

console.log('Destination:', dest);
console.log(`To copy: ${todo.length}   Copied: ${copied}   Failed: ${failed.length}   Removed (flagged only): ${removed.length}`);
for (const f of failed) console.log('  FAILED:', f);
for (const [p] of removed.slice(0, 10)) console.log('  removed in ideals, left in place:', p);
if (failed.length) process.exitCode = 1;
