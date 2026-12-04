// Loads Outlook Message-IDs into request-ids.json from one paste, so mailer replies thread onto requests sent from Outlook.
// Usage: paste the "Subject <id>" table the Glean chat prints (List messages on sentitems, select subject and internetMessageId),
// then: npm run ids < pasted.txt   (or pipe it in). Existing entries are kept, same subjects are replaced.
import { readFileSync, writeFileSync, existsSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

const ID = /<([^<>\s]+@[^<>\s]+)>/;

/** {subject: messageId} from pasted lines such as "Sign-off request [E17-03]\t<DM8...@...outlook.com>". Lines without an id are skipped. */
export function parseIds(text) {
  const out = {};
  for (const line of String(text).split(/\r?\n/)) {
    const m = line.match(ID);
    const subject = m ? line.slice(0, m.index).replace(/[|\t]/g, ' ').replace(/^\s*(re|fw|fwd)\s*:\s*/i, '').trim() : '';
    if (subject) out[subject] = m[1];
  }
  return out;
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const file = new URL('./request-ids.json', import.meta.url);
  const found = parseIds(readFileSync(0, 'utf8'));
  const merged = { ...(existsSync(file) ? JSON.parse(readFileSync(file, 'utf8')) : {}), ...found };
  writeFileSync(file, JSON.stringify(merged, null, 2) + '\n');
  console.log(`${Object.keys(found).length} ids written: ${Object.keys(found).join(', ') || 'none found'}`);
}
