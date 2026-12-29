// Run: node notify.test.mjs
import assert from 'node:assert';
process.env.SMTP_PASSWORD = 's3cret';
import { buildMail } from './notify.mjs';

const run = {
  failure: { step: 'copy', trace: 'locator.fill: Timeout 20000ms exceeded.\n  - fill("hunter2")\n  at https://auth.example.test/x?token=abc123\n  pw=s3cret' },
  report: { New: ['Documents/Payroll.pdf'], Changed: [], Unchanged: [], Removed: [] },
  sync: { copied: 0, toCopy: 1, failed: ['Documents/Payroll.pdf'] },
};
const { subject, text, html, attachments } = buildMail({ project: 'Demo', startedAt: new Date('2026-01-02T03:04:05Z'), run, seconds: 7, log: 'step one\nfill("hunter2") s3cret' });
assert.equal(subject, '[Ideals sync] FAILED - Demo - 2026-01-02 03:04 UTC');
assert.match(text, /Failed step: copy/);
assert.match(text, /new 1, changed 0/);
assert.match(text, /Reason: locator\.fill: Timeout 20000ms exceeded\./);
assert.match(text, /Technical trace:/);
assert.doesNotMatch(text, /Payroll|hunter2|abc123|s3cret/);
assert.match(html, /Ideals sync failed/);
assert.match(html, /fill\(&quot;\*\*\*&quot;/);
assert.doesNotMatch(html, /Payroll|hunter2|abc123|s3cret/);
assert.match(text, /What to check: Check that OneDrive/);
assert.equal(attachments[0].filename, 'sync-run-2026-01-02T0304.log');
assert.match(attachments[0].content, /step one/);
assert.doesNotMatch(attachments[0].content, /hunter2|s3cret/);
console.log('notify.test OK');
