// Email alert after a sync run. Settings come from .env: see .env.example.
// A success mail has counts only. A failure mail adds the reason and the technical trace, with passwords and
// URL query strings masked. The trace can hold local paths and file names.
//
// Send a test mail:  node notify.mjs --test
import nodemailer from 'nodemailer';
import { existsSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { getSecret } from './secret.mjs';

// Playwright writes typed values into its error log (fill("...")), so mask those as well as the passwords in .env.
export function redact(text, env = process.env) {
  let out = String(text)
    .replace(/\b(fill|type|pressSequentially)\((["']).*\2/g, '$1("***"')
    .replace(/(https?:\/\/[^\s?#"']+)[?#][^\s"']*/g, '$1?***');
  for (const key of ['IDEALS_PASSWORD', 'SMTP_PASSWORD']) if (env[key]) out = out.replaceAll(env[key], '***');
  return out;
}

const MAX_TRACE_LINES = 40;
export const reasonOf = (trace) => {
  const lines = trace.trim().split('\n');
  return (lines.find((l) => /Error:|Timeout \d+ms exceeded/.test(l)) ?? lines.at(-1) ?? '').trim();
};

const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
const FOOTER = 'Details: _sync-logs/sync-log.md in the project folder of the library.';

// Inline CSS and tables only: mail clients drop style sheets.
function toHtml(result, rows, reason, trace) {
  const color = result === 'OK' ? '#1a7f37' : '#c62828';
  const cell = 'padding:6px 0;font-size:14px;vertical-align:top;';
  return `<div style="font-family:Segoe UI,Arial,sans-serif;color:#222;max-width:640px;border:1px solid #e3e3e3;border-radius:6px;overflow:hidden">
<div style="background:${color};color:#fff;padding:14px 20px;font-size:18px;font-weight:600">Ideals sync ${result === 'OK' ? 'succeeded' : 'failed'}</div>
<div style="padding:16px 20px">
<table cellpadding="0" cellspacing="0" style="border-collapse:collapse;width:100%">${rows.map(([k, v]) => `<tr><td style="${cell}color:#777;width:110px">${esc(k)}</td><td style="${cell}">${esc(v)}</td></tr>`).join('')}</table>
${reason ? `<div style="margin-top:14px;padding:12px;background:#fdecea;border-left:4px solid ${color};font-size:14px">${esc(reason)}</div>` : ''}
${trace ? `<div style="margin-top:16px;font-size:13px;color:#777">Technical trace</div><pre style="margin:6px 0 0;padding:12px;background:#f6f8fa;border-radius:4px;font-family:Consolas,monospace;font-size:12px;line-height:1.5;white-space:pre-wrap;word-break:break-all">${esc(trace)}</pre>` : ''}
<div style="margin-top:16px;font-size:12px;color:#999">${FOOTER}</div>
</div></div>`;
}

// What the person who gets the failure mail should look at first.
const CHECKS = {
  download: 'Sign in to Ideals by hand: password, 2FA or CAPTCHA, and download rights. See the screenshot m1-failure.png in the downloads folder on the server.',
  compare: 'Check that the download step saved a ZIP in the downloads folder on the server, and that the disk is not full.',
  copy: 'Check that OneDrive is signed in and syncing, and that the folder in IDEALS_SYNC_DIR exists and has free space.',
  'destination folder': 'Fix IDEALS_SYNC_DIR in .env.',
  'lookup files': 'Check IDEALS_LIBRARY_URL in .env, and that no file in the library is open or locked.',
  settings: 'Fix IDEALS_ROOM_URL in .env.',
};
const MAX_LOG_CHARS = 1_000_000;

export function buildMail({ project, startedAt, run, seconds, log = '' }) {
  const result = run.failure ? 'FAILED' : 'OK';
  const when = `${startedAt.toISOString().slice(0, 16).replace('T', ' ')} UTC`;
  // VS Code's terminal debugger adds its own two lines to a child's output.
  const trace = redact(run.failure?.trace ?? '').replace(/^(Debugger attached\.|Waiting for the debugger to disconnect\.\.\.)\r?\n?/gm, '')
    .trim().split('\n').slice(-MAX_TRACE_LINES).join('\n');
  const reason = run.failure ? reasonOf(trace) || 'no error text was captured' : '';
  const rows = [['Project', project], ['Started', when], ['Result', result]];
  if (run.failure) rows.push(['Failed step', run.failure.step], ['What to check', CHECKS[run.failure.step] ?? 'Read the attached log.']);
  const r = run.report;
  if (r) rows.push(['Files', `new ${r.New.length}, changed ${r.Changed.length}, unchanged ${r.Unchanged.length}, removed in Ideals ${r.Removed.length}`]);
  if (run.sync) rows.push(['Copied', `${run.sync.copied} of ${run.sync.toCopy}, failed ${run.sync.failed.length}`]);
  rows.push(['Duration', `${seconds} seconds`]);
  const lines = rows.map(([k, v]) => `${k}: ${v}`);
  if (reason) lines.push(`Reason: ${reason}`);
  lines.push('', FOOTER);
  if (trace) lines.push('', 'Technical trace:', trace);
  const mail = { subject: `[Ideals sync] ${result} - ${project} - ${when}`, text: lines.join('\n'), html: toHtml(result, rows, reason, trace) };
  // Failures only: the whole output of the run, masked the same way as the trace.
  if (run.failure && log) mail.attachments = [{ filename: `sync-run-${startedAt.toISOString().slice(0, 16).replace(':', '')}.log`, content: redact(log).slice(-MAX_LOG_CHARS) }];
  return mail;
}

// Never throws: a mail problem must not change the result of the sync. Returns true when the server accepted the mail.
export async function sendMail(mail, env = process.env) {
  if (!env.SMTP_HOST) {
    console.warn('WARNING: SMTP_HOST is not set, so no email was sent.');
    return false;
  }
  try {
    const port = Number(env.SMTP_PORT) || 587;
    const from = env.SMTP_FROM || env.SMTP_USER;
    const info = await nodemailer.createTransport({
      host: env.SMTP_HOST,
      port,
      secure: port === 465,
      requireTLS: true, // never send the password over a plain connection
      auth: { user: env.SMTP_USER, pass: getSecret('SMTP_PASSWORD', 'ideals-smtp-secret.txt') },
      connectionTimeout: 30_000,
      greetingTimeout: 30_000,
      socketTimeout: 30_000,
    }).sendMail({ from: { name: env.SMTP_FROM_NAME || 'Ideals sync', address: from }, to: env.ALERT_TO || from, ...mail });
    // "Accepted" is not "delivered": the line below is what to give the mail admin for a message trace.
    console.log(`Email sent. From ${from}. Accepted for: ${info.accepted.join(', ')}. Server reply: ${info.response}. Message-ID: ${info.messageId}`);
    if (info.rejected.length) console.warn(`WARNING: the server rejected: ${info.rejected.join(', ')}`);
    return true;
  } catch (err) {
    console.error('WARNING: could not send the email:', err.message.split('\n')[0]);
    return false;
  }
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const envFile = join(dirname(fileURLToPath(import.meta.url)), '.env');
  if (existsSync(envFile)) process.loadEnvFile(envFile);
  if (!process.argv.includes('--test')) {
    console.log('Usage: node notify.mjs --test');
    process.exit(2);
  }
  const ok = await sendMail({ subject: '[Ideals sync] Test email', text: 'The alert settings work.' });
  process.exit(ok ? 0 : 1);
}
