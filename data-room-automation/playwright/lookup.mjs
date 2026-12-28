// The lookup files Glean reads to answer "where is file X", "what changed" and "which projects are synced".
//   <sync folder>/_index/projects.md           one row per project synced on this machine
//   <sync folder>/<Project>/_index/<folder>.md one file per top folder, with status and link
//   <sync folder>/<Project>/_index/changes.md  what each run changed, newest first
import { existsSync, mkdirSync, readdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';

const MAX_ENTRIES = 200;
export const REMOVED = 'Removed in Ideals, kept in this library';

export function statusOf(rec, dest) {
  if (rec.status === 'removed') return REMOVED;
  return rec.synced_sha256 === rec.sha256 && rec.synced_dest === dest ? 'Synced' : 'Not yet copied';
}

// base is the web address of the sync folder in SharePoint or OneDrive. "?web=1" opens the file in the browser.
export function fileLink(base, project, path) {
  if (!base) return null;
  const enc = (part) => encodeURIComponent(part).replace(/[()']/g, (c) => `%${c.charCodeAt(0).toString(16)}`);
  const root = new URL(base).href.replace(/\/+$/, '');
  return `${root}/${[project, ...path.split('/')].map(enc).join('/')}?web=1`;
}

const esc = (t) => t.replaceAll('|', '\\|');
const when = (d) => `${d.toISOString().slice(0, 16).replace('T', ' ')} UTC`;
const readJson = (p, fallback) => (existsSync(p) ? JSON.parse(readFileSync(p, 'utf8')) : fallback);

// The top folder under Documents names the lookup file. A file that sits directly in Documents goes to "Top level".
const topFolder = (path) => {
  const parts = path.split('/');
  return parts.length > 2 ? parts[1] : 'Top level';
};

function folderFiles(indexDir, project, files, dest, base, startedAt) {
  const groups = new Map();
  for (const [path, rec] of Object.entries(files)) {
    const key = topFolder(path);
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push([path, rec]);
  }
  for (const [folder, items] of groups) {
    const rows = items.sort(([a], [b]) => a.localeCompare(b)).map(([path, rec]) => {
      const status = statusOf(rec, dest);
      const link = status === 'Not yet copied' ? null : fileLink(base, project, path);
      const parts = path.split('/');
      return `| ${esc(parts.at(-1))} | ${esc(parts.slice(0, -1).join('/'))} | ${status} | ${link ? `[Open](${link})` : 'no link'} |`;
    });
    writeFileSync(join(indexDir, `${folder}.md`), [
      `# ${project}: files in ${folder}`,
      '',
      `Project: ${project}. Folder: ${folder}. ${rows.length} files. Last run: ${when(startedAt)}.`,
      '',
      '| File | Folder path | Status | Link |',
      '|---|---|---|---|',
      ...rows,
      '',
    ].join('\n'));
  }
}

function changes(indexDir, project, { report, failed, failure, files, dest, base, startedAt }) {
  const file = join(indexDir, 'changes.md');
  const old = existsSync(file) ? readFileSync(file, 'utf8') : '';
  const entries = old.includes('\n## ') ? old.slice(old.indexOf('\n## ') + 1).split(/\n(?=## )/).map((e) => e.trim()) : [];

  const item = (path) => {
    const rec = files[path];
    const link = rec && statusOf(rec, dest) !== 'Not yet copied' ? fileLink(base, project, path) : null;
    return link ? `- [${path.replace(/[[\]]/g, '\\$&')}](${link})` : `- ${path}`;
  };
  const block = (title, list) => (list?.length ? [`### ${title} (${list.length})`, ...list, ''] : []);
  const rep = report ?? { New: [], Changed: [], Removed: [], Unchanged: [], Skipped: [] };
  // A first sync would repeat every file. The folder lists already hold them, so only the count is written.
  const first = rep.New.length > 0 && !rep.Changed.length && !rep.Removed.length && !rep.Unchanged.length;
  const body = [
    ...(failure ? [`Run failed at step: ${failure.step}.`, ''] : []),
    ...(first ? [`First sync: ${rep.New.length} new files. See the folder lists for every file.`, ''] : block('New', rep.New.map(item))),
    ...block('Changed', rep.Changed.map(item)),
    ...block('Removed in Ideals', rep.Removed.map(item)),
    ...block('Failed to copy', failed?.map((f) => `- ${f}`)),
    ...block('Skipped, name or length not allowed', rep.Skipped?.map((s) => `- ${s.path} (${s.reason})`)),
  ];
  if (body.length) entries.unshift([`## ${when(startedAt)}`, '', ...body].join('\n').trim());

  writeFileSync(file, [
    `# ${project}: changes`,
    '',
    `Project: ${project}. Last run: ${when(startedAt)}, ${failure ? 'FAILED' : 'OK'}. Runs with no changes are not listed below. Newest first.`,
    '',
    entries.slice(0, MAX_ENTRIES).join('\n\n'),
    '',
  ].join('\n'));
}

// Each project keeps a small status file beside its manifest. The project list is built from all of them,
// so a run for one project never drops the others.
function projectList(stateRoot, syncRoot) {
  const rows = readdirSync(stateRoot, { withFileTypes: true })
    .filter((d) => d.isDirectory() && existsSync(join(stateRoot, d.name, 'status.json')))
    .map((d) => [d.name, readJson(join(stateRoot, d.name, 'status.json'))])
    .sort(([a], [b]) => a.localeCompare(b))
    .map(([name, s]) => `| ${esc(name)} | ${s.files} | ${s.lastRun} | ${s.result} | ${s.lastOk ?? 'never'} |`);
  mkdirSync(join(syncRoot, '_index'), { recursive: true });
  writeFileSync(join(syncRoot, '_index', 'projects.md'), [
    '# Data room projects synced',
    '',
    `${rows.length} projects are synced.`,
    '',
    '| Project | Files in Ideals | Last run | Last result | Last successful run |',
    '|---|---|---|---|---|',
    ...rows,
    '',
  ].join('\n'));
}

// dest is the project folder inside the sync folder. stateRoot holds one state folder per project.
export function writeLookup({ project, dest, syncRoot, stateRoot, base, report, failed, failure, startedAt }) {
  const stateDir = join(stateRoot, project);
  const indexDir = join(dest, '_index');
  mkdirSync(indexDir, { recursive: true });
  mkdirSync(stateDir, { recursive: true });
  const files = readJson(join(stateDir, 'manifest.json'), { files: {} }).files;

  folderFiles(indexDir, project, files, dest, base, startedAt);
  changes(indexDir, project, { report, failed, failure, files, dest, base, startedAt });

  const statusPath = join(stateDir, 'status.json');
  writeFileSync(statusPath, JSON.stringify({
    files: Object.values(files).filter((r) => r.status === 'present').length,
    lastRun: when(startedAt),
    result: failure ? 'FAILED' : 'OK',
    lastOk: failure ? (readJson(statusPath, {}).lastOk ?? null) : when(startedAt),
  }));
  projectList(stateRoot, syncRoot);
}
