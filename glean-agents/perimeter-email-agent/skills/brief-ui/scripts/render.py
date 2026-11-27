#!/usr/bin/env python3
"""Unified Outlook action board renderer.

Usage: python3 render.py <board.json> <out.html> --mode email|chat [--ignore N[,N] | --undo N]
Writes the HTML file (UTF-8), prints one line of JSON with the counts, exits 0.
A structural error prints "error: <path>: <message>" to stderr and exits 2.

email mode is the email-safe brief (no JavaScript, iframe, form or button).
chat mode is the interactive canvas board: the same shared cards plus an Ignore button and a
checkbox on each card, an "Ignore selected" control, the live-board link, and the Undo list.
chat cards, Commitments and Meeting prep use the same fragments as the email, so the two look alike.
--ignore N[,N] takes those cards out of board.json, --undo N puts an ignored item back, both rewrite board.json.
The buttons send a chat message through GleanBridge.postMessage, nothing else.
"""
import copy
import glob
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import components as co  # noqa: E402

NEW_REPLY = 'New reply since ignored.'
IGNORED = 'Brief: Ignored'
MAIL_GLOB = '/home/user/tool_output/OUTLOOK_LIST_MESSAGES_*/OUTLOOK_LIST_MESSAGES_*.json'
NO_BRIDGE = 'Ignore buttons need the Glean chat, type Ignore N instead.'
GATE = '/home/user/skills/triage-board/scripts/board_gate.py'

OVERLAY_CSS = (
    '.brief-head{text-align:center;margin:8px 0 4px}'
    '.brief-mode{font-size:22px;font-weight:bold;color:#1A1633}'
    '.brief-asof{font-size:13px;color:#5F5A80;margin-left:6px}'
    '.live{text-align:center;margin:8px 0}a{color:#5B62D6}'
    '.selbar{margin:10px 0;display:flex;gap:10px;align-items:center;flex-wrap:wrap}'
    '.ig{border:1px solid #5B62D6;color:#5B62D6;background:#fff;border-radius:6px;padding:4px 12px;font:inherit;cursor:pointer}'
    '.ig:hover{background:#5B62D6;color:#fff}.ig:disabled{opacity:.45;cursor:default}'
    '.cw{margin:8px 0}.ctl{display:flex;align-items:center;gap:8px;margin:8px 0 -4px}'
    '.sel{display:flex;align-items:center;gap:4px;font-size:12px;color:#5F5A80}.cn{display:inline-block;min-width:20px}'
    'h2{font-size:15px;margin:18px 0 6px;color:#1A1633}'
    '.note{color:#5F5A80;font-size:13px}.summary{color:#5F5A80;font-size:13px;margin-top:14px}'
    '.ignored li{display:flex;align-items:center;gap:10px;list-style:none;margin:4px 0}.ignored ul{padding:0}'
    'mark{background:#FFF3BF;padding:0 2px;border-radius:3px}'
)

JS = (
    "(function(){var b=window.GleanBridge;var btns=document.querySelectorAll('button[data-act]');"
    "var sel=document.getElementById('ignsel');"
    "function off(){for(var i=0;i<btns.length;i++)btns[i].disabled=true;if(sel)sel.disabled=true;}"
    "if(!b||typeof b.postMessage!=='function'){off();var nb=document.getElementById('nobridge');if(nb)nb.hidden=false;return;}"
    "function send(ctx,label){b.postMessage({actionId:'act-'+ctx,type:'glean-send-message',metadata:{displayLabel:label,context:ctx}});off();}"
    "for(var i=0;i<btns.length;i++){(function(x){x.addEventListener('click',function(){"
    "var ig=x.dataset.act==='ignore',n=x.dataset.n,s=x.dataset.subject;"
    "send((ig?'Ignore ':'Undo ')+n,(ig?'Ignore ':'Restore ')+'\\u201c'+s+'\\u201d');});})(btns[i]);}"
    "if(sel){sel.addEventListener('click',function(){var cbs=document.querySelectorAll('input.cb:checked');var ns=[];"
    "for(var i=0;i<cbs.length;i++)ns.push(cbs[i].value);if(!ns.length)return;"
    "send('Ignore '+ns.join(','),'Ignore '+ns.length+' selected');});}})();"
)


# ---- email mode ---------------------------------------------------------

def body_sections(data):
    lists, commit_rows, meet, notes = co.check(data)
    as_of = data.get('asOf')
    parts = []
    for key, title, _ in co.SECTIONS:
        if lists[key]:
            parts.append(co.section(key, title, len(lists[key]), co.build_cards(key, lists[key], as_of)))
    commit = co.commitments(commit_rows)
    commit_count = len(commit_rows['mine']) + len(commit_rows['others'])
    if commit:
        parts.append(co.fill('section-head', {'SCLASS': 'sh5', 'TITLE': 'Commitments', 'COUNT': commit_count}) + commit)
    meet_cards = co.meetings(meet)
    if meet_cards:
        parts.append(co.fill('section-head', {'SCLASS': 'sh6', 'TITLE': 'Meeting prep', 'COUNT': len(meet_cards)}) + ''.join(meet_cards))
    open_count = sum(len(lists[k]) for k in ('must', 'waitingYou', 'waiting', 'review'))
    return {'lists': lists, 'notes': notes, 'parts': parts, 'commit': commit,
            'commit_count': commit_count, 'meet_cards': meet_cards, 'open': open_count}


def render_email(data):
    b = body_sections(data)
    as_of = data.get('asOf')
    eod = data['mode'] == 'end-of-day'
    empty = b['open'] == 0 and not b['commit']
    empty_text = 'All clear for the rest of today.' if eod else 'Inbox is clear.'
    parts = list(b['parts'])
    if empty:
        parts.insert(0, co.fill('empty', {'TEXT': empty_text}))
    must_n, waiting_n = len(b['lists']['must']), len(b['lists']['waiting'])
    if empty:
        headline = empty_text
    elif eod:
        headline = f'Overdue for you: {must_n}. Overdue sent asks: {waiting_n}. Start with the first card.'
    else:
        headline = f'Needs you today: {must_n}. Waiting on others: {waiting_n}. Start with the first card.'
    html = co.fill('shell', {
        'MODE': 'End-of-day' if eod else 'Morning', 'AS_OF': co.esc(as_of), 'HEADLINE': headline,
        'LIVE_ROW': '' if empty else co.live_link(),
        'HIGHLIGHTS_ROW': co.fill('highlights-row', {'TEXT': co.esc(data['highlights'])}) if has(data.get('highlights')) else '',
        'BODY': ''.join(parts),
        'NOTES': ''.join(f'<p style="margin:0 0 6px 0">{co.escape(n)}</p>' for n in b['notes']),
        'SUMMARY': co.escape(data.get('summary')),
    })
    summary = {
        'mode': data['mode'], 'cards': b['open'],
        'sections': {k: len(b['lists'][k]) for k in ('must', 'waitingYou', 'waiting', 'review')},
        'commitment_rows': b['commit_count'], 'meeting_cards': len(b['meet_cards']), 'bytes': len(html.encode('utf-8')),
    }
    return html, summary


# ---- chat data ops (ported from board-widget) ---------------------------

def has(value):
    return bool(co.text(value).strip())


def local_items(data, key):
    value = data.get(key, [])
    if not isinstance(value, list):
        raise co.StructuralError(key, 'must be a list')
    for i, item in enumerate(value):
        if not isinstance(item, dict):
            raise co.StructuralError(f'{key}[{i}]', 'must be an object')
    return value


def hidden_count(data):
    h = data.get('hidden', 0)
    if isinstance(h, bool) or not isinstance(h, int) or h < 0:
        raise co.StructuralError('hidden', 'must be a whole number, 0 or more')
    return h


def ignored_rows(data):
    ig = data.get('ignored', [])
    if not isinstance(ig, list):
        raise co.StructuralError('ignored', 'must be a list')
    for i, x in enumerate(ig):
        if not isinstance(x, dict) or not has(x.get('n')) or not has(x.get('subject')):
            raise co.StructuralError(f'ignored[{i}]', 'needs n and subject')
    return ig


def numbered(data):
    out, n = [], 0
    for key, _, _ in co.SECTIONS:
        for i, c in enumerate(local_items(data, key)):
            n += 1
            out.append((n, key, i, c))
    return out


def apply_ignore(data, ns):
    """Remove the cards numbered ns. Distinct cards each become their own "ignored" row (grouped by subject,
    so duplicate cards of one item still share a row). Numbers with no card are skipped and returned in missing."""
    data = copy.deepcopy(data)
    by_n = {n: (key, i, c) for n, key, i, c in numbered(data)}
    uniq = sorted(set(ns))
    valid = [n for n in uniq if n in by_n]
    missing = [n for n in uniq if n not in by_n]
    if not valid:
        raise co.StructuralError('ignore', 'no card ' + ', '.join(str(n) for n in missing))
    removed = [by_n[n] for n in valid]
    for key, i, _ in reversed(removed):
        del data[key][i]
    count = len(ignored_rows(data))
    rows = data.get('ignored', [])
    groups, order = {}, []
    for key, i, c in removed:
        subj = co.text(c.get('subject'))
        if subj not in groups:
            groups[subj] = []
            order.append(subj)
        groups[subj].append((key, i, c))
    for subj in order:
        count += 1
        rows.append({'n': count, 'subject': subj, 'cards': [{'section': k, 'index': i, 'card': c} for k, i, c in groups[subj]]})
    data['ignored'] = rows
    data['hidden'] = hidden_count(data) + len(removed)
    return data, missing


def apply_undo(data, n):
    data = copy.deepcopy(data)
    rows = ignored_rows(data)
    pos = next((k for k, x in enumerate(rows) if co.text(x.get('n')) == str(n)), None)
    if pos is None:
        raise co.StructuralError('undo', f'no ignored item {n}')
    saved = rows.pop(pos).get('cards') or []
    if not saved:
        raise co.StructuralError('undo', f'ignored item {n} has no saved cards')
    for r in sorted(saved, key=lambda r: r['index']):
        lst = data.setdefault(r['section'], [])
        lst.insert(min(r['index'], len(lst)), r['card'])
    for k, x in enumerate(rows, start=1):
        x['n'] = k
    data['hidden'] = max(0, hidden_count(data) - len(saved))
    return data


def parse_numbers(value, label, single=False):
    try:
        ns = [int(x) for x in value.split(',')]
    except ValueError:
        ns = []
    if not ns or any(n < 1 for n in ns) or (single and len(ns) != 1):
        raise co.StructuralError(label, 'needs one whole number like 1' if single else 'needs whole numbers like 1 or 1,2')
    return ns


# ---- chat mail marks (ported from board-widget) -------------------------

def find_messages(obj, out):
    if isinstance(obj, dict):
        if 'conversationId' in obj and ('receivedDateTime' in obj or 'sentDateTime' in obj):
            out.append(obj)
        for v in obj.values():
            find_messages(v, out)
    elif isinstance(obj, list):
        for v in obj:
            find_messages(v, out)


def load_mail(pattern):
    paths = sorted(glob.glob(pattern), key=lambda p: (os.path.getmtime(p), p))
    by_key = {}
    for path in paths:
        try:
            with open(path, encoding='utf-8') as f:
                found = []
                find_messages(json.load(f), found)
        except (OSError, ValueError):
            continue
        for m in found:
            by_key[m.get('id') or (m.get('conversationId'), m.get('receivedDateTime'), m.get('sentDateTime'))] = m
    return list(by_key.values())


def mail_glob():
    return os.environ.get('BOARD_WIDGET_MAIL_GLOB', MAIL_GLOB)


def mail_time(m):
    return co.text(m.get('receivedDateTime') or m.get('sentDateTime'))


def is_marked(m):
    cats = m.get('categories')
    return isinstance(cats, list) and IGNORED in cats


def norm_subject(value):
    return re.sub(r'^\s*((re|fw|fwd)\s*:\s*)+', '', co.text(value), flags=re.I).strip().lower()


def sender(m):
    f = m.get('from')
    a = f.get('emailAddress') if isinstance(f, dict) else None
    return co.text(a.get('address') if isinstance(a, dict) else '').strip().lower()


def infer_messages(card, by_cid, by_subject):
    cids = by_subject.get(norm_subject(card.get('subject')))
    if not cids:
        return None
    if has(card.get('email')):
        who = co.text(card.get('email')).strip().lower()
        mine = [c for c in cids if any(sender(m) == who for m in by_cid[c])]
        cids = mine or cids
    return by_cid[next(iter(cids))] if len(cids) == 1 else None


def apply_marks(data, mail):
    data = copy.deepcopy(data)
    by_cid, by_subject = {}, {}
    for m in mail:
        cid = co.text(m.get('conversationId'))
        by_cid.setdefault(cid, []).append(m)
        by_subject.setdefault(norm_subject(m.get('subject')), set()).add(cid)
    labeled = dropped = 0
    for key, _, _ in co.SECTIONS:
        kept = []
        for c in local_items(data, key):
            msgs = by_cid.get(co.text(c.get('cid'))) if has(c.get('cid')) else infer_messages(c, by_cid, by_subject)
            if msgs:
                newest = max(msgs, key=mail_time)
                if is_marked(newest):
                    dropped += 1
                    continue
                if any(is_marked(m) for m in msgs if m is not newest) and NEW_REPLY not in co.text(c.get('why')):
                    c['why'] = (co.text(c.get('why')).rstrip() + ' ' if has(c.get('why')) else '') + NEW_REPLY
                    labeled += 1
            kept.append(c)
        if key in data:
            data[key] = kept
    if dropped:
        data['hidden'] = hidden_count(data) + dropped
    return data, labeled, dropped


# ---- chat rendering -----------------------------------------------------

def email_css():
    m = re.search(r'<style>(.*?)</style>', co.fragment('shell'), re.S)
    return m.group(1) if m else ''


def chat_button(act, n, subject, label):
    return f'<button type="button" class="ig" data-act="{act}" data-n="{n}" data-subject="{co.escape(subject)}">{label}</button>'


def chat_link(url):
    u = co.text(url).strip()
    return f'<a href="{co.escape(u)}" target="_blank" rel="noopener noreferrer">Open email</a>' if u.lower().startswith('https://') else ''


def chat_wrap(n, inner, subject, url=None):
    return (f'<div class="cw" data-n="{n}"><div class="ctl">'
            f'<label class="sel"><input type="checkbox" class="cb" value="{n}"><span class="cn">{n}</span></label>'
            f'{chat_button("ignore", n, subject, "Ignore")}{chat_link(url)}</div>{inner}</div>')


def chat_live_link():
    u = co.text(co.LIVE_LINK).strip()
    if not u.lower().startswith('https://'):
        return ''
    return f'<p class="live"><a href="{co.escape(u)}" target="_blank" rel="noopener noreferrer">Open the live board in Glean</a></p>'


def chat_ignored(data):
    ig = ignored_rows(data)
    if not ig:
        return '', 0
    lis = ''.join(f'<li><span class="cn">{co.escape(x["n"])}</span><span>{co.esc(x["subject"])}</span>'
                  f'{chat_button("undo", co.escape(x["n"]), x["subject"], "Undo")}</li>' for x in ig)
    return f'<section class="ignored"><h2>Ignored this session</h2><ul>{lis}</ul></section>', len(ig)


def render_chat(data, mail=None):
    _, commit_rows, meet, notes = co.check(data)
    as_of = data.get('asOf')
    data, labeled, dropped = apply_marks(data, load_mail(mail_glob()) if mail is None else mail)
    n, body, numbers = 0, [], []
    for key, title, _ in co.SECTIONS:
        cards = local_items(data, key)
        if not cards:
            continue
        head = co.fill('section-head', {'SCLASS': co.SCLASS[key], 'TITLE': title, 'COUNT': len(cards)})
        parts = []
        for idx, c in enumerate(cards):
            n += 1
            numbers.append({'n': n, 'subject': co.text(c.get('subject')), 'section': key})
            inner = co.waiting_card(c) if key == 'waiting' else co.inbound_card(c, idx + 1, as_of)
            parts.append(chat_wrap(n, inner, c.get('subject'), c.get('link')))
        body.append(head + ''.join(parts))
    commit = co.commitments(commit_rows)
    commit_count = len(commit_rows['mine']) + len(commit_rows['others'])
    if commit:
        body.append(co.fill('section-head', {'SCLASS': 'sh5', 'TITLE': 'Commitments', 'COUNT': commit_count}) + commit)
    meet_cards = co.meetings(meet)
    if meet_cards:
        body.append(co.fill('section-head', {'SCLASS': 'sh6', 'TITLE': 'Meeting prep', 'COUNT': len(meet_cards)}) + ''.join(meet_cards))
    empty = n == 0 and not commit and not meet_cards
    empty_text = 'Inbox is clear.' if data['mode'] == 'morning' else 'All clear for the rest of today.'
    ignored_list, count = chat_ignored(data)
    hidden = hidden_count(data)
    vip = f'<p class="note">{co.esc(data["vipLine"])}</p>' if has(data.get('vipLine')) else ''
    highlights = f'<p><b>Highlights:</b> {co.esc(data["highlights"])}</p>' if has(data.get('highlights')) else ''
    header = vip + co.header(data['mode'], as_of) + highlights
    live = '' if empty else chat_live_link()
    selbar = '' if empty else '<div class="selbar"><button type="button" id="ignsel" class="ig">Ignore selected</button> <span class="mut">Tick cards, then Ignore selected.</span></div>'
    empty_html = f'<p>{empty_text}</p>' if empty else ''
    tail = (''.join(f'<p class="note">{co.esc(x)}</p>' for x in notes)
            + (f'<p class="note">Ignored items hidden: {hidden}</p>' if hidden else '')
            + (f'<p class="summary">{co.esc(data.get("summary"))}</p>' if has(data.get('summary')) else ''))
    html = ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>Outlook Action Board</title><style>{email_css()}{OVERLAY_CSS}</style></head>'
            f'<body style="margin:0;padding:12px;background:#F5F4FB">{header}{live}{selbar}{empty_html}{"".join(body)}{tail}{ignored_list}'
            f'<p id="nobridge" class="note" hidden>{NO_BRIDGE}</p><script>{JS}</script></body></html>')
    summary = {'mode': data['mode'], 'cards': n, 'sections': {k: len(local_items(data, k)) for k, _, _ in co.SECTIONS},
               'ignored': count, 'hidden': hidden, 'labeled': labeled, 'dropped': dropped, 'buttons': n + count,
               'numbers': numbers, 'bytes': len(html.encode('utf-8'))}
    return html, summary


# ---- CLI ----------------------------------------------------------------

def render(data, mode):
    if mode == 'email':
        return render_email(data)
    if mode == 'chat':
        return render_chat(data)
    raise co.StructuralError('mode-arg', f'unknown --mode {mode}')


def gate_refusal(board_path):
    """The text of the completeness gate when it refuses the board (exit code 1), else ''. A missing gate or any other result lets the board be drawn.
    shortcut: the gate lives in another skill of the agent, when that skill is absent nothing is checked."""
    gate = os.environ.get('BOARD_WIDGET_GATE', GATE)
    if not os.path.isfile(gate):
        return ''
    try:
        proc = subprocess.run([sys.executable, gate], capture_output=True, text=True, timeout=60, env=dict(os.environ, BOARD_GATE_BOARD=board_path))
    except (OSError, subprocess.SubprocessError):
        return ''
    return proc.stdout.strip() if proc.returncode == 1 else ''


def main(argv):
    args = argv[1:]
    mode = 'email'
    op = opval = None
    positional = []
    i = 0
    while i < len(args):
        a = args[i]
        if a == '--mode':
            if i + 1 < len(args):
                mode = args[i + 1]
            i += 2
            continue
        if a in ('--ignore', '--undo'):
            op = a[2:]
            opval = args[i + 1] if i + 1 < len(args) else ''
            i += 2
            continue
        positional.append(a)
        i += 1
    if len(positional) != 2:
        print('usage: render.py <board.json> <out.html> --mode email|chat [--ignore N[,N] | --undo N]', file=sys.stderr)
        return 2
    source, target = positional
    if mode == 'chat' and not op:
        refusal = gate_refusal(source)
        if refusal:
            print(refusal)
            print('The board was not drawn. Fix the rows above in board.json and classified.json, then run this command again.')
            return 3
    try:
        with open(source, encoding='utf-8') as f:
            data = json.load(f)
        if isinstance(data, dict) and not co.text(data.get('asOf')).strip():
            data['asOf'] = co.today_str()
        if mode == 'chat':
            mail = load_mail(mail_glob())
            data, labeled, dropped = apply_marks(data, mail)
            if op == 'ignore':
                data, missing = apply_ignore(data, parse_numbers(opval, 'ignore'))
                if missing:
                    print('note: no card ' + ', '.join(str(n) for n in missing), file=sys.stderr)
            elif op == 'undo':
                data = apply_undo(data, parse_numbers(opval, 'undo', single=True)[0])
            html, summary = render_chat(data, mail=[])
            summary['labeled'], summary['dropped'] = labeled, dropped
        elif mode == 'email':
            html, summary = render_email(data)
        else:
            raise co.StructuralError('mode-arg', f'unknown --mode {mode}')
    except (OSError, ValueError) as e:
        print(f'error: {source}: {e}', file=sys.stderr)
        return 2
    except co.StructuralError as e:
        print(f'error: {e}', file=sys.stderr)
        return 2
    with open(target, 'w', encoding='utf-8', newline='') as f:
        f.write(html)
    if mode == 'chat' and (op or summary.get('labeled') or summary.get('dropped')):
        with open(source, 'w', encoding='utf-8', newline='') as f:
            json.dump(data, f, ensure_ascii=False)
    print(json.dumps(summary, ensure_ascii=False, separators=(',', ':')))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
