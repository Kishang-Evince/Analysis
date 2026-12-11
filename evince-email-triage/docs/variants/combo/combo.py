#!/usr/bin/env python3
"""Combined board: bento summary (size = priority), triage tabs (Open, Later, Reference), two-pane review (list left, full card right).

Usage: combo.py <board.json> <out.html>
Every field of every card is in the detail pane. Read-only, no write actions.
"""
import html
import json
import sys

SRC, OUT = sys.argv[1], sys.argv[2]
d = json.load(open(SRC, encoding='utf-8'))
E = lambda s: html.escape(str(s if s is not None else ''), quote=True)
ok = lambda v: v not in (None, '', [], {})

# every card, numbered in reading order
cards = []
n = 0
for key in ('must', 'waitingYou', 'waiting', 'review'):
    for v in d.get(key, []):
        n += 1
        cards.append({'n': n, 'key': key, 'v': v})

TAB_OF = {'must': 'open', 'waitingYou': 'open', 'review': 'open', 'waiting': 'later'}
TONE = {'must': 'crit', 'waitingYou': 'warn', 'waiting': 'teal', 'review': 'ok'}


def who(c):
    return c['v'].get('recipients') if c['key'] == 'waiting' else c['v'].get('person')


def ask(c):
    return c['v'].get('asked') if c['key'] == 'waiting' else c['v'].get('ask')


def due_text(c):
    if c['key'] == 'waiting':
        return f"{c['v'].get('daysWaiting')} days waiting" if ok(c['v'].get('daysWaiting')) else ''
    return c['v'].get('due') or ''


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


def is_passed(c):
    return 'passed' in str(c['v'].get('due', '')).lower()


def is_today(c):
    return 'Dec 11, 2026' in str(c['v'].get('due', ''))


c_ = d.get('commitments', {})
meet_entries = [str(e) for e in d.get('meetings', {}).get('entries', []) if str(e).strip()]
counts = {
    'must': len(d.get('must', [])), 'waitingYou': len(d.get('waitingYou', [])),
    'waiting': len(d.get('waiting', [])), 'review': len(d.get('review', [])),
    'commit': len(c_.get('mine', [])) + len(c_.get('others', [])), 'meet': len(meet_entries),
}
passed = sum(1 for c in cards if is_passed(c))

# bento summary: the must-do tile is the largest, sizes follow priority
bento = (
    f'<a class="tile hero" href="#tab-open"><span class="k">Must do today</span>'
    f'<b>{counts["must"]}</b><span class="sub">{passed} past their due date</span></a>'
    f'<a class="tile" href="#tab-open"><span class="k">Waiting on your response</span><b>{counts["waitingYou"]}</b></a>'
    f'<a class="tile" href="#tab-later"><span class="k">Waiting on others</span><b>{counts["waiting"]}</b></a>'
    f'<a class="tile" href="#tab-open"><span class="k">Review quickly</span><b>{counts["review"]}</b></a>'
    f'<a class="tile wide" href="#tab-ref"><span class="k">Commitments and meetings</span>'
    f'<b>{counts["commit"]} <small>commitments</small> &middot; {counts["meet"]} <small>meeting prep</small></b></a>'
)


def list_row(c):
    return (f'<button class="row {TONE[c["key"]]}" type="button" data-n="{c["n"]}">'
            f'<span class="num">{c["n"]}</span>'
            f'<span class="rw"><b>{E(who(c))}</b><span class="ask">{E(ask(c))}</span></span>'
            f'<span class="due">{E(due_text(c))}</span></button>')


open_cards = [c for c in cards if TAB_OF[c['key']] == 'open']
later_cards = [c for c in cards if TAB_OF[c['key']] == 'later']
# passed first, then today, then the rest; within a bucket keep reading order
open_cards.sort(key=lambda c: (0 if is_passed(c) else 1 if is_today(c) else 2, c['n']))


def pane(c):
    return (f'<section class="pane" id="d-{c["n"]}" hidden><div class="ph"><span class="num">{c["n"]}</span>'
            f'<div><h2>{E(who(c))}</h2><p class="sub">{E(c["v"].get("subject"))}</p></div></div>'
            f'<p class="ask-big">{E(ask(c))}</p><div class="fields">{fields(c)}</div></section>')


ref_commits = ''.join(
    f'<li><b>{E(r.get("who"))}</b> {E(r.get("what"))} <span class="k">{E(r.get("due"))}</span> '
    f'<span class="k">{E(r.get("status"))}</span>{" <span class=chip>Overdue</span>" if r.get("overdue") else ""}</li>'
    for kind in ('mine', 'others') for r in c_.get(kind, []))


def meet_block(e):
    lines = [x for x in e.split('\n') if x.strip()]
    return (f'<div class="meet"><b>{E(lines[0])}</b>'
            + ''.join(f'<p>{E(x)}</p>' for x in lines[1:]) + '</div>')


ref_meet = ''.join(meet_block(e) for e in meet_entries)

first = open_cards[0]['n'] if open_cards else (cards[0]['n'] if cards else 0)

CSS = """
:root{--bg:#F7F2E8;--surface:#FFFDF8;--sunken:#EFE7D6;--ink:#16302A;--muted:#485C55;--line:rgba(22,48,42,.14);
--sage:#DDE8D9;--sun:#F2B441;--sun-soft:#FCEBC6;--sun-text:#7A5206;--crit:#A8431F;--crit-soft:#F6DCCD;--pine:#1D5547;--teal:#2F6F68;
--serif:"Fraunces","Iowan Old Style","Palatino Linotype",Georgia,serif;--sans:"Figtree","Helvetica Neue",Arial,sans-serif;color-scheme:light}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#10261F;--surface:#173A31;--sunken:#1D463B;--ink:#F7F2E8;--muted:#BFD2C8;--line:rgba(247,242,232,.18);--sage:#1D463B;--sun-soft:#3A3014;--sun-text:#F6C566;--crit:#F2A07F;--crit-soft:#3E2419;--pine:#A9D5D0;--teal:#A9D5D0;color-scheme:dark}}
:root[data-theme="dark"]{--bg:#10261F;--surface:#173A31;--sunken:#1D463B;--ink:#F7F2E8;--muted:#BFD2C8;--line:rgba(247,242,232,.18);--sage:#1D463B;--sun-soft:#3A3014;--sun-text:#F6C566;--crit:#F2A07F;--crit-soft:#3E2419;--pine:#A9D5D0;--teal:#A9D5D0;color-scheme:dark}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 var(--sans);-webkit-font-smoothing:antialiased}
.wrap{max-width:1180px;margin:0 auto;padding:28px 24px 72px}
header{display:flex;justify-content:space-between;align-items:flex-end;gap:16px;flex-wrap:wrap;margin-bottom:18px}
h1{font:400 clamp(38px,6vw,58px)/1.05 var(--serif);margin:4px 0 0;letter-spacing:-.02em}
h1 em{font-style:normal;color:var(--sun-text)}
.eyebrow{font:700 12px var(--sans);letter-spacing:.12em;text-transform:uppercase;color:var(--muted)}
.vo{font-size:14px;color:var(--muted);background:var(--surface);border:1px solid var(--line);border-radius:999px;padding:8px 16px}
.bento{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));grid-auto-rows:minmax(118px,auto);gap:12px;background:var(--sage);border-radius:28px;padding:16px}
.tile{background:var(--surface);border-radius:18px;padding:16px 18px;color:var(--ink);text-decoration:none;display:flex;flex-direction:column;justify-content:space-between;min-width:0}
.tile b{font:400 44px/1 var(--serif);letter-spacing:-.02em}
.tile small{font:500 14px var(--sans);color:var(--muted)}
.tile.hero{grid-column:span 2;grid-row:span 2;background:var(--sun);color:#16302A}
.tile.hero .k,.tile.hero .sub{color:#16302A}
.tile.hero b{font-size:96px}
.tile.wide{grid-column:span 2}
.k{font:700 12px var(--sans);letter-spacing:.08em;text-transform:uppercase;color:var(--muted)}
.sub{font-size:14px;color:var(--muted)}
.tabs{display:flex;gap:6px;margin:26px 0 14px;border-bottom:1px solid var(--line)}
.tabs a{padding:10px 16px;border-radius:999px 999px 0 0;color:var(--muted);text-decoration:none;font-weight:600}
.tabs a[aria-selected="true"]{color:var(--ink);background:var(--surface);box-shadow:inset 0 -3px 0 var(--sun)}
.tabs .count{font-size:12px;background:var(--sunken);border-radius:999px;padding:1px 8px;margin-left:6px}
.split{display:grid;grid-template-columns:minmax(300px,420px) 1fr;gap:18px;align-items:start}
.tabpanel{display:none}.tabpanel.on{display:block}
.list{display:flex;flex-direction:column;gap:8px}
.row{display:grid;grid-template-columns:32px 1fr auto;gap:10px;align-items:center;text-align:left;background:var(--surface);border:1px solid var(--line);border-radius:16px;padding:12px 14px;cursor:pointer;color:var(--ink);font:inherit;width:100%}
.row:hover{border-color:rgba(22,48,42,.3)}
.row[aria-current="true"]{box-shadow:0 0 0 2px var(--sun)}
.num{display:inline-grid;place-items:center;width:30px;height:30px;border-radius:999px;background:var(--sage);color:var(--pine);font:600 15px var(--serif)}
.rw b{display:block;font-weight:600}
.rw .ask{font-size:14px;color:var(--muted);display:block}
.due{font-size:12px;font-weight:700;color:var(--muted);text-align:right;white-space:nowrap}
.row.crit .due{color:var(--crit)}
.row.warn .due{color:var(--sun-text)}
.detail{background:var(--surface);border-radius:28px;padding:26px 28px;position:sticky;top:18px;box-shadow:0 18px 40px -18px rgba(22,48,42,.22)}
.ph{display:flex;gap:14px;align-items:center;margin-bottom:12px}
.ph h2{font:400 30px/1.1 var(--serif);margin:0}
.ask-big{font:400 26px/1.3 var(--serif);margin:10px 0 18px;padding:16px 18px;background:var(--sunken);border-radius:18px}
.fields{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px 18px}
.f{display:flex;flex-direction:column}
.f .v{font-size:15px}
.refs{display:grid;grid-template-columns:1fr 1fr;gap:18px}
.refcard{background:var(--surface);border-radius:18px;padding:18px 20px}
.refcard h3{font:400 24px var(--serif);margin:0 0 10px}
.commits{list-style:none;margin:0;padding:0}
.commits li{padding:10px 0;border-bottom:1px solid var(--line)}
.chip{font-size:12px;font-weight:700;background:var(--crit-soft);color:var(--crit);border-radius:999px;padding:1px 9px;margin-left:6px}
.meet{background:var(--sunken);border-radius:14px;padding:12px 14px;margin-bottom:8px}
.meet p{margin:2px 0;font-size:14px}
footer{margin-top:34px;padding-top:16px;border-top:1px solid var(--line);color:var(--muted);font-size:14px}
button:focus-visible,a:focus-visible{outline:2px solid var(--pine);outline-offset:3px}
@media (max-width:900px){.bento{grid-template-columns:repeat(2,minmax(0,1fr))}.split{grid-template-columns:1fr}.detail{position:static}.refs{grid-template-columns:1fr}}
@media (max-width:560px){.fields{grid-template-columns:1fr}.tile.hero b{font-size:72px}}
@media (prefers-reduced-motion:reduce){*{transition:none!important}}
"""

JS = """
(function(){
  var rows=[].slice.call(document.querySelectorAll('.row'));
  var panes=[].slice.call(document.querySelectorAll('.pane'));
  function select(n){
    rows.forEach(function(r){r.setAttribute('aria-current', r.dataset.n==n?'true':'false');});
    panes.forEach(function(p){p.hidden = p.id!=='d-'+n;});
  }
  function tab(name){
    ['open','later','ref'].forEach(function(t){
      var a=document.getElementById('tab-'+t), p=document.getElementById('panel-'+t);
      var on = t===name;
      if(a) a.setAttribute('aria-selected', on?'true':'false');
      if(p) p.classList.toggle('on', on);
    });
  }
  rows.forEach(function(r){r.addEventListener('click',function(){select(r.dataset.n);});});
  document.querySelectorAll('[data-tab]').forEach(function(a){a.addEventListener('click',function(e){e.preventDefault();tab(a.dataset.tab);});});
  document.querySelectorAll('a[href^="#tab-"]').forEach(function(a){a.addEventListener('click',function(e){e.preventDefault();tab(a.getAttribute('href').slice(5));});});
  tab('open'); select(FIRST);
})();
"""


def build():
    tabs = ('<nav class="tabs" role="tablist">'
            f'<a id="tab-open" href="#" role="tab" data-tab="open" aria-selected="true">Open <span class="count">{len(open_cards)}</span></a>'
            f'<a id="tab-later" href="#" role="tab" data-tab="later" aria-selected="false">Later <span class="count">{len(later_cards)}</span></a>'
            '<a id="tab-ref" href="#" role="tab" data-tab="ref" aria-selected="false">Reference</a></nav>')
    panel_open = (f'<section id="panel-open" class="tabpanel on" role="tabpanel">'
                  f'<div class="list">{"".join(list_row(c) for c in open_cards)}</div></section>')
    panel_later = (f'<section id="panel-later" class="tabpanel" role="tabpanel">'
                   f'<div class="list">{"".join(list_row(c) for c in later_cards)}</div></section>')
    panel_ref = (f'<section id="panel-ref" class="tabpanel" role="tabpanel"><div class="refs">'
                 f'<div class="refcard"><h3>Commitments</h3><ul class="commits">{ref_commits}</ul></div>'
                 f'<div class="refcard"><h3>Meeting prep</h3>{ref_meet}</div></div></section>')
    body = (f'<div class="wrap"><header><div><div class="eyebrow">{E(d.get("asOf"))} &middot; {E(d.get("vipLine"))}</div>'
            '<h1>Daily <em>brief</em></h1></div>'
            '<div class="vo">View only. Ignore, Undo and draft Re-write need write access.</div></header>'
            f'<section class="bento" aria-label="Summary">{bento}</section>{tabs}'
            f'<div class="split"><div class="col">{panel_open}{panel_later}{panel_ref}</div>'
            f'<aside class="detail">{"".join(pane(c) for c in cards)}</aside></div>'
            f'<footer>{E(d.get("summary"))}</footer></div>')
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>Daily brief, combined</title><style>{CSS}</style></head><body>{body}'
            f'<script>{JS.replace("FIRST", str(first))}</script></body></html>')


with open(OUT, 'w', encoding='utf-8') as f:
    f.write(build())
print(OUT, 'cards', len(cards), 'open', len(open_cards), 'later', len(later_cards))
