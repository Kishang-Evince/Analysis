#!/usr/bin/env python3
"""Variant 3: focus deck. One card at a time, full width. Progress dots and a counter show where you are.
Previous and next buttons and the arrow keys move through the queue. The last step is a wrap-up with commitments and
meeting prep. Every card field is on the card.

Usage: focus.py <board.json> <out.html>
Read-only. Script only moves between cards and tabs.
"""
import html
import json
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


def tag(c):
    v = c['v']
    if c['key'] == 'waiting':
        return f"{v.get('daysWaiting')} days waiting" if ok(v.get('daysWaiting')) else ''
    due = str(v.get('due', ''))
    if 'passed' in due.lower():
        return 'Past due'
    if 'Dec 11, 2026' in due:
        return 'Due today'
    return due or 'No due date'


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


def card_html(c, idx, total):
    link = (f'<a class="btn" href="{E(c["v"].get("link"))}" target="_blank" rel="noopener noreferrer">Open in Outlook</a>'
            if ok(c['v'].get('link')) else '')
    return (f'<section class="step" data-i="{idx}" aria-label="Card {c["n"]} of {total}"{"" if idx == 0 else " hidden"}>'
            f'<p class="kind"><span class="n">{c["n"]}</span>{E(KIND[c["key"]])} &middot; {E(tag(c))}</p>'
            f'<h2>{E(ask(c))}</h2><p class="by">{E(who(c))}</p>'
            f'<p class="why">{E(c["v"].get("why") if c["key"] != "waiting" else c["v"].get("responses"))}</p>'
            f'<div class="fields">{fields(c)}</div>'
            f'<div class="acts">{link}</div></section>')


steps = ''.join(card_html(c, i, len(cards)) for i, c in enumerate(cards))
dots = ''.join(f'<button class="dot" type="button" data-go="{i}" aria-label="Go to card {i + 1}">{i + 1}</button>'
               for i in range(len(cards)))

ledger = ''
for kind, label in (('mine', 'Mine'), ('others', 'Others owe me')):
    for r in c_.get(kind, []):
        ledger += (f'<li><b>{E(r.get("who"))}</b> {E(r.get("what"))}'
                   f'<span class="k">{E(r.get("due"))} &middot; {E(r.get("status"))}'
                   f'{" &middot; Overdue" if r.get("overdue") else ""} &middot; {E(label)}</span></li>')
cal = ''
for e in meet:
    lines = [ln for ln in e.split('\n') if ln.strip()]
    cal += (f'<div class="event"><p class="t">{E(lines[0])}</p>'
            + ''.join(f'<p>{E(x)}</p>' for x in lines[1:]) + '</div>')

must = len(d.get('must', []))
past = sum(1 for c in cards if tag(c) == 'Past due')
head = (f'{must} must do today, {past} past due. Work through {len(cards)} cards, then wrap up.' if cards
        else 'Nothing to work through today.')

CSS = """
:root{--bg:#EEF1EF;--card:#FFFFFF;--ink:#1B2420;--muted:#5E6B64;--line:#D6DDD8;--accent:#2B6A55;--warn:#9A4A12;--soft:#E3ECE7}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#0F1613;--card:#18211D;--ink:#E8EEEA;--muted:#9AA8A0;--line:#2A3731;--accent:#7CC6A8;--warn:#F0B07A;--soft:#1F2B26;color-scheme:dark}}
:root[data-theme="dark"]{--bg:#0F1613;--card:#18211D;--ink:#E8EEEA;--muted:#9AA8A0;--line:#2A3731;--accent:#7CC6A8;--warn:#F0B07A;--soft:#1F2B26;color-scheme:dark}
*{box-sizing:border-box}
body{margin:0;min-height:100vh;background:var(--bg);color:var(--ink);font:16px/1.55 "Inter","Helvetica Neue",Arial,sans-serif;-webkit-font-smoothing:antialiased}
.wrap{max-width:820px;margin:0 auto;padding:22px 20px 60px}
.top{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap}
h1{font:600 22px/1.2 "Inter",sans-serif;margin:0;letter-spacing:-.01em}
.top .d{font-size:13px;color:var(--muted)}
.head{font-size:15px;color:var(--muted);margin:6px 0 16px}
.vo{font-size:13px;color:var(--muted);margin:0 0 14px}
.dots{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 18px}
.dot{width:34px;height:34px;border-radius:50%;border:1px solid var(--line);background:var(--card);color:var(--ink);font:600 13px "Inter",sans-serif;cursor:pointer}
.dot[aria-current="true"]{background:var(--accent);border-color:var(--accent);color:#fff}
.dot.done{border-color:var(--accent)}
.bar{height:4px;background:var(--line);border-radius:4px;overflow:hidden;margin:0 0 18px}
.bar i{display:block;height:100%;background:var(--accent);width:0;transition:width .3s ease}
.card{background:var(--card);border:1px solid var(--line);border-radius:20px;padding:28px 28px 22px;box-shadow:0 1px 2px rgba(0,0,0,.04),0 16px 36px -22px rgba(0,0,0,.25)}
.kind{margin:0 0 10px;font:600 13px/1.4 "Inter",sans-serif;color:var(--muted);text-transform:uppercase;letter-spacing:.06em}
.kind .n{display:inline-grid;place-items:center;width:24px;height:24px;border-radius:50%;background:var(--soft);color:var(--accent);margin-right:8px;font-size:12px;vertical-align:middle}
.card h2{font:600 30px/1.2 "Inter",sans-serif;letter-spacing:-.02em;margin:0 0 6px}
.by{margin:0 0 10px;font-weight:600;color:var(--muted)}
.why{margin:0 0 18px;font-size:17px}
.fields{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px 22px;border-top:1px solid var(--line);padding-top:16px}
.f{display:flex;flex-direction:column}
.k{font:700 11px/1.3 "Inter",sans-serif;text-transform:uppercase;letter-spacing:.07em;color:var(--muted)}
.f .v{font-size:15px}
.acts{margin-top:18px}
.btn{display:inline-block;background:var(--accent);color:#fff;text-decoration:none;border-radius:12px;padding:10px 18px;font-weight:600}
.nav{display:flex;justify-content:space-between;gap:10px;margin-top:16px}
.nav button{flex:1;padding:14px;border-radius:14px;border:1px solid var(--line);background:var(--card);color:var(--ink);font:600 15px "Inter",sans-serif;cursor:pointer}
.nav button:disabled{opacity:.4;cursor:default}
.wrapup{margin-top:26px;background:var(--card);border:1px solid var(--line);border-radius:20px;padding:22px 24px}
.wrapup h3{font:600 17px "Inter",sans-serif;margin:0 0 10px}
.wrapup ul{list-style:none;margin:0;padding:0}
.wrapup li{padding:10px 0;border-bottom:1px solid var(--line)}
.wrapup li .k{display:block;margin-top:2px;text-transform:none;letter-spacing:0;font-weight:500}
.event{border:1px solid var(--line);border-radius:14px;padding:12px 14px;margin-bottom:8px}
.event .t{font-weight:700;margin:0 0 2px}
.event p{margin:2px 0;font-size:14px}
.foot{margin-top:22px;font-size:13px;color:var(--muted)}
button:focus-visible,a:focus-visible{outline:2px solid var(--accent);outline-offset:3px}
@media (max-width:620px){.fields{grid-template-columns:1fr}.card{padding:22px 18px}.card h2{font-size:24px}}
@media (prefers-reduced-motion:reduce){*{transition:none!important}}
"""

JS = """
(function(){
  var steps=[].slice.call(document.querySelectorAll('.step'));
  var dots=[].slice.call(document.querySelectorAll('.dot'));
  var prev=document.getElementById('prev'), next=document.getElementById('next');
  var bar=document.querySelector('.bar i'), counter=document.getElementById('counter');
  var total=steps.length, i=0, seen={};
  function show(k){
    if(k<0||k>=total) return;
    i=k; seen[k]=true;
    steps.forEach(function(s,j){ s.hidden = j!==k; });
    dots.forEach(function(d,j){ d.setAttribute('aria-current', j===k?'true':'false'); if(seen[j]) d.classList.add('done'); });
    prev.disabled = k===0; next.disabled = k===total-1;
    if(counter) counter.textContent = (k+1)+' of '+total;
    if(bar) bar.style.width = (((k+1)/total)*100)+'%';
  }
  prev.addEventListener('click',function(){show(i-1);});
  next.addEventListener('click',function(){show(i+1);});
  dots.forEach(function(d){d.addEventListener('click',function(){show(parseInt(d.dataset.go,10));});});
  document.addEventListener('keydown',function(e){
    if(e.target.tagName==='INPUT'||e.target.tagName==='TEXTAREA') return;
    if(e.key==='ArrowRight') show(i+1);
    if(e.key==='ArrowLeft') show(i-1);
  });
  if(total) show(0);
})();
"""


def build():
    empty = '' if cards else '<p>No cards today.</p>'
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>Daily brief, focus</title><style>{CSS}</style></head><body><div class="wrap">'
            f'<div class="top"><h1>Daily brief</h1><span class="d">{E(d.get("asOf"))} &middot; {E(d.get("vipLine"))}</span></div>'
            f'<p class="head">{E(head)}</p>'
            '<p class="vo">View only. Ignore, Undo and draft Re-write need write access and are not available yet.</p>'
            f'<div class="dots" role="group" aria-label="Card queue">{dots}</div>'
            '<div class="bar" aria-hidden="true"><i></i></div>'
            f'{empty}{steps}'
            '<div class="nav"><button id="prev" type="button">Previous</button>'
            '<button id="next" type="button">Next</button></div>'
            f'<p class="foot"><span id="counter">{1 if cards else 0} of {len(cards)}</span> &middot; Arrow keys move between cards.</p>'
            f'<section class="wrapup" aria-label="Wrap-up"><h3>Commitments</h3><ul>{ledger}</ul>'
            f'<h3 style="margin-top:18px">Meeting prep</h3>{cal}</section>'
            f'<p class="foot">{E(d.get("summary"))}</p>'
            f'</div><script>{JS}</script></body></html>')


with open(OUT, 'w', encoding='utf-8') as f:
    f.write(build())
print(OUT, 'cards', len(cards))
