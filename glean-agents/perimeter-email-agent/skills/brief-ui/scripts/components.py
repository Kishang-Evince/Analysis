#!/usr/bin/env python3
"""Shared component layer for the unified Outlook action board renderer.

One source of the card, section, commitment, meeting, header, summary and live-link HTML,
used by both the email mode and the chat mode of render.py. No KPI tiles, no chart, no weekly.
Ported from skills/brief-render/scripts/render_brief.py (test-mailer/brief-render.mjs is the oracle).
"""
import datetime
import functools
import math
import os
import re

ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets')
MODES = ('morning', 'end-of-day')
MODE_LABELS = {'morning': 'Morning', 'end-of-day': 'End-of-day'}
SECTIONS = (
    ('must', 'Must Do Today', 'sh1'),
    ('waitingYou', 'Waiting on Your Response', 'sh2'),
    ('waiting', 'Waiting on Others', 'sh3'),
    ('review', 'Review Quickly', 'sh4'),
)
MONTHS = {m: i + 1 for i, m in enumerate(('Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'))}
# Link of the button "Open the live board in Glean". Opens the agent run page.
# shortcut: the agent id is fixed here, set it to the published agent when V2 is published and build the zip again.
LIVE_LINK = 'https://app.glean.com/chat/agents/9953ac0a90ab49c9b72298bfd3b89815?qe=https%3A%2F%2Fperimeterhealthcare-be.glean.com'


class StructuralError(Exception):
    """The JSON does not have the shape of the contract. Carries the path of the offending value."""

    def __init__(self, path, message):
        super().__init__(f'{path}: {message}')


def text(value):
    return '' if value is None else str(value)


def escape(value):
    return text(value).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')


def esc(value):
    """HTML escape of the four characters & < > ". A missing or empty value is written as "not given"."""
    return escape(value) if text(value).strip() else 'not given'


def number(value):
    try:
        n = float(text(value).strip())
    except ValueError:
        return 0
    return int(n) if math.isfinite(n) else 0


def round_half_up(x):
    return math.floor(x + 0.5)


@functools.lru_cache(maxsize=None)
def fragment(name):
    with open(os.path.join(ASSETS, f'{name}.html'), encoding='utf-8', newline='') as f:
        content = f.read()
    return content[:-1] if content.endswith('\n') else content


def fill(name, mapping):
    """Replaces @@KEY@@ in one pass, so a value that contains @@KEY@@ is never expanded. Raises KeyError for a missing key."""
    return re.sub(r'@@(\w+)@@', lambda m: text(mapping[m.group(1)]), fragment(name), flags=re.ASCII)


def live_link():
    """The email button row, or nothing when LIVE_LINK is not an https address. The mode decides when to show it."""
    link = text(LIVE_LINK).strip()
    if not link.lower().startswith('https://'):
        return ''
    return fill('live-link', {'URL': escape(link)})


def plural(n, word):
    return f'{n} {word}{"" if n == 1 else "s"}'


def initials(name):
    return ''.join(w[0].upper() for w in text(name).split()[:2]) or '?'


def flag(value):
    """True for a real mark. The strings "false", "no", "none" and "not given" mean the mark is absent."""
    if isinstance(value, str):
        return value.strip().lower() not in ('', 'false', 'no', 'none', 'not given')
    return bool(value)


def demark(value):
    """Plain text from light markdown: drop ** and __ emphasis marks and a leading list bullet (- * or bullet)."""
    s = re.sub(r'\*\*|__', '', text(value))
    return re.sub(r'^\s*[-*•]\s+', '', s)


def pill(cls, label):
    return fill('pill', {'PCLASS': cls, 'TEXT': esc(label)})


def pills(c):
    return {'VIP_PILL': pill('pv', 'VIP') if flag(c.get('vip')) else '', 'TOPIC_PILL': pill('pt', f'Topic: {c["topic"]}') if flag(c.get('topic')) else ''}


def row_text(label, value):
    return fill('row-text', {'LABEL': label, 'TEXT': esc(value)}) if text(value).strip() else ''


def row_kv(label, value):
    return fill('row-kv', {'LABEL': label, 'TEXT': esc(value)}) if text(value).strip() else ''


def date_of(value):
    m = re.search(r'([A-Z][a-z]{2}) (\d{1,2}), (\d{4})', text(value))
    if not m or m.group(1) not in MONTHS:
        return None
    try:
        return datetime.date(int(m.group(3)), MONTHS[m.group(1)], 1).toordinal() + int(m.group(2)) - 1
    except ValueError:
        return None


def today_str():
    """Today as "Nov 27, 2026", the date form the board uses. The AS_OF_DATE input is gone, so asOf is always the real date."""
    d = datetime.date.today()
    return f'{list(MONTHS)[d.month - 1]} {d.day}, {d.year}'


def days_from_due(due, as_of):
    """Whole days between the first date in the due text and as_of, only when the due text ends with "passed", else 0."""
    if not re.search(r'passed\s*\Z', text(due)):
        return 0
    start, end = date_of(due), date_of(as_of)
    if start is None or end is None:
        return 0
    return max(0, end - start)


def days_of(c, as_of):
    return days_from_due(c.get('due'), as_of) if c.get('days') is None else number(c['days'])


def inbound_days(n):
    return (plural(n, 'day'), 'dpr' if n >= 5 else 'dpa') if n > 0 else ('Not overdue', 'dpn')


def waiting_days(n):
    return plural(n, 'day'), 'dpr' if n >= 8 else 'dpa' if n >= 4 else 'dpn'


def meta_row(c):
    """The Original ask, Latest update, More asks and Also waiting on values folded into one line. Empty fields are left out."""
    bits = [f'{label}: {escape(c.get(key))}' for label, key in
            (('Original', 'original'), ('Latest', 'latest'), ('More', 'more'), ('Also', 'also')) if text(c.get(key)).strip()]
    return fill('row-meta', {'TEXT': ' · '.join(bits)}) if bits else ''


def inbound_card(c, rank, as_of):
    days, dclass = inbound_days(days_of(c, as_of))
    return fill('card-inbound', {
        'RANK': rank, 'PERSON': esc(c.get('person')), **pills(c), 'SUBJECT': esc(c.get('subject')), 'DCLASS': dclass, 'DAYS': days,
        'ASK': esc(c.get('ask')), 'ACTION': esc(c.get('action')), 'CONFIDENCE': esc(c.get('confidence')), 'OWNERSHIP': esc(c.get('ownership')),
        'MESSAGES': esc(c.get('messages')), 'WHY': esc(c.get('why')), 'DUE': esc(c.get('due')), 'META_ROW': meta_row(c),
    })


def waiting_card(c):
    days_waiting = number(c.get('daysWaiting'))
    days, dclass = waiting_days(days_waiting)
    return fill('card-waiting', {
        'INITIALS': escape(initials(text(c.get('recipients')).split(',')[0])), 'RECIPIENTS': esc(c.get('recipients')), **pills(c),
        'SUBJECT': esc(c.get('subject')), 'DCLASS': dclass, 'DAYS': days, 'ASKED': esc(c.get('asked')), 'SENT': esc(c.get('sent')),
        'STALENESS': esc(c.get('staleness')), 'DAYS_WAITING': days_waiting, 'FOLLOW_UP': esc(c.get('followUp')),
        'RESPONSES_ROW': row_kv('Responses', c.get('responses')),
    })


def build_cards(key, items, as_of):
    """The card HTML for one section. Waiting on Others uses the waiting card, the rest use the inbound card."""
    if key == 'waiting':
        return [waiting_card(c) for c in items]
    return [inbound_card(c, i + 1, as_of) for i, c in enumerate(items)]


SCLASS = {key: sclass for key, _, sclass in SECTIONS}


def section(key, title, count, cards_html):
    """A section head plus its cards, joined. cards_html is the list from build_cards."""
    return fill('section-head', {'SCLASS': SCLASS.get(key, 'sh1'), 'TITLE': title, 'COUNT': count}) + ''.join(cards_html)


def commitments(c):
    def listing(label, rows, rclass, role):
        if not rows:
            return ''
        body = ''.join(fill('commit-row', {
            'RCLASS': rclass, 'BADGE': escape(initials(text(r.get('who')))) if text(r.get('who')) else '', 'WHO': esc(demark(r.get('who'))), 'ROLE': role,
            'STATUS': esc(r.get('status')), 'OVERDUE': fragment('overdue-pill') if flag(r.get('overdue')) else '', 'WHAT': esc(demark(r.get('what'))), 'DUE': esc(r.get('due')),
        }) for r in rows)
        return fill('commit-list', {'LABEL': label, 'ROWS': body})
    return listing('Mine', c['mine'], 'rk', 'You owe') + listing('Others owe me', c['others'], 'rw', 'Owes you')


def meeting_card(entry, rank, unsummarized):
    """One meeting: the first line is "title, time", the lines after it are the prep notes. The time is what follows the last comma."""
    first, *rest = text(entry).split('\n')
    cut = first.rfind(', ')
    title, time = (first, '') if cut == -1 else (first[:cut], first[cut + 2:])
    return fill('meeting-card', {
        'RCLASS': 'rk', 'BADGE': rank, 'TITLE': escape(demark(title)), 'TIME': escape(demark(time)), 'PILL': pill('dpa', 'Not summarized') if unsummarized else '',
        'NOTES_ROW': fill('meeting-notes', {'DETAILS': '<br>'.join(escape(demark(line)) for line in rest)}) if rest else '',
    })


def meetings(m):
    entries, unsummarized = m['entries'], m['unsummarized']
    return [meeting_card(e, i + 1, False) for i, e in enumerate(entries)] + [meeting_card(u, len(entries) + i + 1, True) for i, u in enumerate(unsummarized)]


def header(mode, as_of):
    """The board title block, shared by both modes: the mode label and the as-of date."""
    return f'<div class="brief-head"><span class="brief-mode">{escape(MODE_LABELS.get(mode, mode))}</span> <span class="brief-asof">{esc(as_of)}</span></div>'


def summary_line(value):
    return f'<p class="summary">{escape(value)}</p>'


def object_list(value, path):
    if value is None:
        return []
    if not isinstance(value, list):
        raise StructuralError(path, 'not a list')
    for i, item in enumerate(value):
        if not isinstance(item, dict):
            raise StructuralError(f'{path}[{i}]', 'not an object')
    return value


def object_of(value, path):
    if value is None:
        return {}
    if not isinstance(value, dict):
        raise StructuralError(path, 'not an object')
    return value


def object_notes(data):
    notes = data.get('notes') if data.get('notes') is not None else []
    if not isinstance(notes, list):
        raise StructuralError('notes', 'not a list')
    return notes


def check(data):
    """Validate the board and return (lists, commit_rows, meet, notes). mode is morning or end-of-day only."""
    if not isinstance(data, dict):
        raise StructuralError('board', 'not an object')
    if data.get('mode') not in MODES:
        raise StructuralError('mode', f'must be one of {", ".join(MODES)}')
    lists = {key: object_list(data.get(key), key) for key, *_ in SECTIONS}
    c = object_of(data.get('commitments'), 'commitments')
    commit = {k: object_list(c.get(k), f'commitments.{k}') for k in ('mine', 'others')}
    m = object_of(data.get('meetings'), 'meetings')
    meet = {}
    for k in ('entries', 'unsummarized'):
        meet[k] = m.get(k) if m.get(k) is not None else []
        if not isinstance(meet[k], list):
            raise StructuralError(f'meetings.{k}', 'not a list')
    return lists, commit, meet, object_notes(data)
