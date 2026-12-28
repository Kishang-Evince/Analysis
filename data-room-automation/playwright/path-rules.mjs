// Rules a file path must meet to be stored in a Windows folder and in SharePoint.
// The unzip step uses it to skip a file that would break the copy, so one bad name never stops a whole run.
// The same rules apply on every system, so Ubuntu tests behave like the Windows server.

// SharePoint stops at 400 characters for the whole address. The site and library prefix also count,
// so the default leaves room for it. Change it with IDEALS_MAX_PATH in .env if the prefix is known.
export const MAX_PATH = Number(process.env.IDEALS_MAX_PATH) || 350;

const BAD_CHARS = /["*:<>?\\|\u0000-\u001f]/;
const RESERVED = /^(con|prn|aux|nul|com[0-9]|lpt[0-9])(\..*)?$/i;
const RESERVED_NAMES = new Set(['.lock', 'desktop.ini']);

// Returns a short reason when the path is not allowed, or null when it is fine. Paths use "/" as the separator.
export function pathProblem(path) {
  if (path.length > MAX_PATH) return `path is ${path.length} characters, the limit is ${MAX_PATH}`;
  for (const part of path.split('/')) {
    if (BAD_CHARS.test(part)) return `"${part}" has a character that Windows or SharePoint rejects`;
    if (part !== part.trim()) return `"${part}" starts or ends with a space`;
    if (part.endsWith('.')) return `"${part}" ends with a dot`;
    if (RESERVED.test(part)) return `"${part}" is a reserved Windows name`;
    if (RESERVED_NAMES.has(part.toLowerCase())) return `"${part}" is a reserved SharePoint name`;
    if (part.startsWith('~$')) return `"${part}" starts with ~$, which SharePoint rejects`;
    if (part.includes('_vti_')) return `"${part}" contains _vti_, which SharePoint rejects`;
  }
  return null;
}

// The project name keeps each room's ZIPs, manifest, files and logs apart. It comes from the room address,
// such as .../project/4/Project_Prosper_z8f3n/documents/all, so two rooms never share a folder by a stale setting.
export function projectName(roomUrl = '') {
  const slug = /\/project\/\d+\/([^/?#]+)/.exec(roomUrl)?.[1] ?? '';
  const name = decodeURIComponent(slug).replace(/_(?=[a-z]*\d)[a-z0-9]{5}$/i, '').replaceAll('_', ' ').trim();
  return name && !name.includes('/') && !pathProblem(name) ? name : null;
}

// A destination folder copied from an Ubuntu .env, such as /home/user/sync, is not a Windows path.
// Node would read it as C:\home\user\sync and write the client files there without a warning.
// Returns a short reason when the folder setting cannot be right on this system, or null when it is fine.
export function destProblem(dest) {
  if (process.platform === 'win32' && /^[\\/](?![\\/])/.test(dest)) {
    return `"${dest}" is not a Windows path. Set IDEALS_SYNC_DIR in .env to the OneDrive folder, for example C:\\Users\\<user>\\OneDrive - <tenant>\\<library>`;
  }
  return null;
}
