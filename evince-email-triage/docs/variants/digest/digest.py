#!/usr/bin/env python3
"""Variant 2: a linear digest. A due-date strip across the week, one generated lead line, then a single column of
numbered stories. Each story shows its ask as the headline and every field inside a details block. Commitments are a
ledger and meeting prep is a calendar block at the foot.

Usage: digest.py <board.json> <out.html>
Read-only. No script except a disclosure toggle (native details).
"""
import html
import json
import re
import sys

SRC, OUT = sys.argv[1], sys.argv[2]
d = json.load(open(SRC, encoding='utf-8'))
E = lambda s: html.escape(str(s if s is not None else ''), quote=True)
ok = lambda v: v not in (None, '', [], {})

cards = []
n = 0
for key in ('must', 'waitingYou', 'waiting', 'review'):
    for v in d.get(key, []):
        n += 1
        cards.append({'n': n, 'key': key, 'v': v})

KIND = {'must': 'Must do today', 'waitingYou': 'Waiting on your response', 'waiting': 'Waiting on others', 'review': 'Review quickly'}
c_ = d.get('commitments', {})
meet = [str(e) for e in d.get('meetings', {}).get('entries', []) if str(e).strip()]


def who(c):
    return c['v'].get('recipients') if c['key'] == 'waiting' else c['v'].get('person')


def ask(c):
    return c['v'].get('asked') if c['key'] == 'waiting' else c['v'].get('ask')


def due_text(c):
    if c['key'] == 'waiting':
        return f"{c['v'].get('daysWaiting')} days waiting" if ok(c['v'].get('daysWaiting')) else ''
    return c['v'].get('due') or ''


def passed(c):
    return 'passed' in str(c['v'].get('due', '')).lower()


def today(c):
    return 'Dec 11, 2026' in str(c['v'].get('due', ''))


def fields(c):
    v = c['v']
    if c['key'] == 'waiting':
        pairs = [('Recipients', v.get('recipients')), ('Subject', v.get('subject')),
                 ('Days waiting', f"{v.get('daysWaiting')} days" if ok(v.get('daysWaiting')) else ''),
                 ('You asked', v.get('asked')), ('Sent', v.get('sent')), ('Staleness', v.get('staleness')),
                 ('Follow-up', v.get('followUp')), ('Responses', v.get('responses')), ('Link', v.get('link'))]
    else:
        pairs = [('Person', v.get('person')), ('Subject', v.get('subject')), ('Topic', v.get('topic')),
                 ('What you need to do', v.get('ask')), ("Why it's here", v.get('why')), ('Due', v.get('due')),
                 ('How sure we are', v.get('confidence')), ('Action', v.get('action')), ('Ownership', v.get('ownership')),
                 ('Messages', v.get('messages')), ('Original', v.get('original')), ('Latest', v.get('latest')),
                 ('More', v.get('more')), ('Link', v.get('link'))]
    return ''.join(f'<div class="f"><span class="k">{E(k)}</span><span class="v">{E(val)}</span></div>'
                   for k, val in pairs if ok(val))


# ----- week strip: every date that appears in a due value, with the item count on it -----
dates = {}


def add(day, kind):
    info = dates.setdefault(day, {'items': 0, 'kinds': set()})
    info['items'] += 1
    info['kinds'].add(kind)


for c in cards:
    for m in re.finditer(r'Dec (\d{1,2}), 2026', str(c['v'].get('due', ''))):
        add(int(m.group(1)), 'action')
for kind in ('mine', 'others'):
    for r in c_.get(kind, []):
        for m in re.finditer(r'Dec (\d{1,2}), 2026', str(r.get('due', ''))):
            add(int(m.group(1)), 'commitment')
for e in meet:
    for m in re.finditer(r'Dec (\d{1,2}), 2026', e):
        add(int(m.group(1)), 'meeting')
lo = min(dates) if dates else 11
hi = max(dates) if dates else 11
days = list(range(min(lo, 11), max(hi, 11) + 1))
TODAY = 11
strip = ''
for day in days:
    info = dates.get(day, {'items': 0, 'kinds': set()})
    cls = 'day' + (' today' if day == TODAY else '') + (' on' if info['items'] else '')
    label = ', '.join(sorted(info['kinds'])) or ''
    strip += (f'<li class="{cls}"><span class="dn">Dec</span><b>{day}</b>'
              f'<span class="dc">{info["items"] or ""}</span><span class="dk">{E(label)}</span></li>')

# ----- lead line: built from counts only -----
past = sum(1 for c in cards if passed(c))
tod = sum(1 for c in cards if today(c))
lead_parts = []
if past:
    lead_parts.append(f'{past} past their due date')
if tod:
    lead_parts.append(f'{tod} due today')
must = len(d.get('must', []))
lead = (f'{must} must-do {"item" if must == 1 else "items"} today'
        + (f', {" and ".join(lead_parts)}' if lead_parts else '')
        + f'. {len(d.get("waitingYou", []))} waiting on your response, {len(d.get("waiting", []))} waiting on others, '
          f'{len(d.get("review", []))} to review quickly.')

# ----- stories: one per card, in reading order -----
stories = ''
for c in cards:
    tag = 'Past due' if passed(c) else ('Due today' if today(c) else (due_text(c) or 'No due date'))
    why = c['v'].get('why') if c['key'] != 'waiting' else c['v'].get('responses')
    stories += (f'<article class="story" id="s{c["n"]}"><div class="kick"><span class="n">{c["n"]}</span>'
                f'<span>{E(KIND[c["key"]])}</span><span class="tag">{E(tag)}</span></div>'
                f'<h2>{E(ask(c))}</h2><p class="by">{E(who(c))}</p>'
                f'<p class="why">{E(why)}</p>'
                f'<details><summary>All fields</summary><div class="fields">{fields(c)}</div></details></article>')

ledger = ''
for kind, label in (('mine', 'Mine'), ('others', 'Others owe me')):
    for r in c_.get(kind, []):
        ledger += (f'<tr><td class="g">{E(label)}</td><td>{E(r.get("who"))}</td><td>{E(r.get("what"))}</td>'
                   f'<td>{E(r.get("due"))}</td><td>{E(r.get("status"))}{" &middot; Overdue" if r.get("overdue") else ""}</td></tr>')

cal = ''
for e in meet:
    lines = [ln for ln in e.split('\n') if ln.strip()]
    cal += '<div class="event">' + f'<p class="t">{E(lines[0])}</p>' + ''.join(f'<p>{E(x)}</p>' for x in lines[1:]) + '</div>'

CSS = """
:root{--paper:#F6F1E7;--ink:#1E1B17;--muted:#6B645A;--rule:#1E1B17;--hair:#D8D0C0;--accent:#8A2B1E;--card:#FFFCF4}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--paper:#17150F;--ink:#EDE7DA;--muted:#A49B8B;--rule:#EDE7DA;--hair:#3A352B;--accent:#E7A08F;--card:#1F1C15;color-scheme:dark}}
:root[data-theme="dark"]{--paper:#17150F;--ink:#EDE7DA;--muted:#A49B8B;--rule:#EDE7DA;--hair:#3A352B;--accent:#E7A08F;--card:#1F1C15;color-scheme:dark}
*{box-sizing:border-box}
body{margin:0;background:var(--paper);color:var(--ink);font:17px/1.6 Georgia,"Iowan Old Style","Palatino Linotype",serif;-webkit-font-smoothing:antialiased}
.page{max-width:760px;margin:0 auto;padding:28px 22px 80px}
.mast{border-top:4px solid var(--rule);border-bottom:1px solid var(--rule);padding:10px 0 12px;display:flex;justify-content:space-between;align-items:baseline;flex-wrap:wrap;gap:8px}
.mast h1{font-size:40px;letter-spacing:-.01em;margin:0;font-weight:700}
.mast .d{font:600 13px/1 system-ui,sans-serif;letter-spacing:.08em;text-transform:uppercase;color:var(--muted)}
.vip{font:600 13px/1.4 system-ui,sans-serif;color:var(--muted);margin:8px 0 0}
.strip{list-style:none;margin:20px 0 6px;padding:0;display:grid;grid-template-columns:repeat(var(--cols),1fr);border-top:1px solid var(--hair);border-bottom:1px solid var(--hair)}
.day{padding:10px 6px;text-align:center;border-right:1px solid var(--hair);min-width:0}
.day:last-child{border-right:0}
.day .dn{display:block;font:600 11px/1 system-ui,sans-serif;text-transform:uppercase;letter-spacing:.08em;color:var(--muted)}
.day b{display:block;font-size:26px;line-height:1.1;font-weight:700}
.day .dc{display:block;font:700 13px/1.2 system-ui,sans-serif;min-height:16px}
.day .dk{display:block;font:500 11px/1.2 system-ui,sans-serif;color:var(--muted);min-height:14px}
.day.on .dc{color:var(--accent)}
.day.today{background:var(--card)}
.day.today b:after{content:" today";font:600 11px system-ui,sans-serif;color:var(--accent);vertical-align:middle}
.lead{font-size:21px;line-height:1.45;margin:22px 0 10px;text-wrap:pretty}
.vo{font:500 13px/1.4 system-ui,sans-serif;color:var(--muted);margin:0 0 6px}
h3.sec{font:700 13px/1 system-ui,sans-serif;text-transform:uppercase;letter-spacing:.1em;border-top:2px solid var(--rule);padding-top:10px;margin:34px 0 8px}
.story{border-bottom:1px solid var(--hair);padding:16px 0 18px}
.kick{display:flex;gap:10px;align-items:center;font:600 12px/1.2 system-ui,sans-serif;letter-spacing:.06em;text-transform:uppercase;color:var(--muted);flex-wrap:wrap}
.kick .n{display:inline-grid;place-items:center;width:22px;height:22px;border:1px solid var(--ink);border-radius:50%;color:var(--ink);font-size:12px}
.kick .tag{margin-left:auto;color:var(--accent)}
.story h2{font-size:25px;line-height:1.25;margin:8px 0 2px;letter-spacing:-.005em}
.by{margin:0;font:600 14px/1.4 system-ui,sans-serif;color:var(--muted)}
.why{margin:6px 0 4px;font-size:16px}
details summary{cursor:pointer;font:600 14px/1.4 system-ui,sans-serif;color:var(--accent);padding:4px 0}
.fields{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px 22px;padding:10px 0 4px;border-top:1px dotted var(--hair);margin-top:6px}
.f{display:flex;flex-direction:column}
.k{font:700 11px/1.3 system-ui,sans-serif;text-transform:uppercase;letter-spacing:.07em;color:var(--muted)}
.f .v{font-size:15px}
table{width:100%;border-collapse:collapse;font:15px/1.4 system-ui,sans-serif}
th,td{text-align:left;padding:8px 6px;border-bottom:1px solid var(--hair);vertical-align:top}
th{font:700 11px system-ui,sans-serif;text-transform:uppercase;letter-spacing:.07em;color:var(--muted);border-bottom:1px solid var(--rule)}
td.g{font:700 11px system-ui,sans-serif;text-transform:uppercase;letter-spacing:.07em;color:var(--muted)}
.event{background:var(--card);border:1px solid var(--hair);padding:14px 16px;margin-bottom:10px}
.event .t{font-weight:700;font-size:18px;margin:0}
.event p{margin:2px 0;font-size:15px}
.foot{margin-top:40px;border-top:1px solid var(--rule);padding-top:12px;font:400 14px/1.5 system-ui,sans-serif;color:var(--muted)}
@media (max-width:560px){.fields{grid-template-columns:1fr}.story h2{font-size:22px}.mast h1{font-size:32px}}
@media (prefers-reduced-motion:reduce){*{transition:none!important}}
"""


def build():
    cols = max(len(days), 1)
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>Daily brief, digest</title><style>{CSS}</style></head><body><main class="page">'
            f'<header class="mast"><h1>Daily brief</h1><span class="d">{E(d.get("asOf"))}</span></header>'
            f'<p class="vip">{E(d.get("vipLine"))}</p>'
            f'<ol class="strip" style="--cols:{cols}">{strip}</ol>'
            f'<p class="lead">{E(lead)}</p>'
            '<p class="vo">View only. Ignore, Undo and draft Re-write need write access and are not available yet.</p>'
            f'<h3 class="sec">Stories</h3>{stories}'
            f'<h3 class="sec">Commitments</h3><table><thead><tr><th></th><th>Who</th><th>What</th><th>Due</th><th>Status</th></tr></thead><tbody>{ledger}</tbody></table>'
            f'<h3 class="sec">Calendar, meeting prep</h3>{cal}'
            f'<footer class="foot">{E(d.get("summary"))}</footer></main></body></html>')


with open(OUT, 'w', encoding='utf-8') as f:
    f.write(build())
print(OUT, 'stories', len(cards), 'days', len(days))
