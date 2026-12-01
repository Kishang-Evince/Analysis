#!/usr/bin/env python3
"""Shared logic of the unified Outlook action board renderer.

Everything both modes need and no markup: validation, dates and days, the KPI numbers, and the plain
values of a card, a commitment row and a meeting. chat_ui.py and email_ui.py turn these into HTML,
so the two outputs show the same content in the same order.
"""
import datetime
import math
import re

MODES = ('morning', 'end-of-day')
MODE_LABELS = {'morning': 'Morning', 'end-of-day': 'End-of-day'}
# key, title, tone. The tone picks the colour of the section dot and the KPI edge in both modes.
SECTIONS = (
    ('must', 'Must do today', 'bad'),
    ('waitingYou', 'Waiting on your response', 'warn'),
    ('waiting', 'Waiting on others', 'teal'),
    ('review', 'Review quickly', 'green'),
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


def has(value):
    return bool(text(value).strip())


def escape(value):
    return text(value).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')


def esc(value):
    """HTML escape of the four characters & < > ". A missing or empty value is written as "not given"."""
    return escape(value) if has(value) else 'not given'


def number(value):
    try:
        n = float(text(value).strip())
    except ValueError:
        return 0
    return int(n) if math.isfinite(n) else 0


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


def https_link(value):
    u = text(value).strip()
    return u if u.lower().startswith('https://') else ''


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


def due_state(due, as_of):
    """overdue, today, dated or none, from the due text of a card. No date in the text means none."""
    if re.search(r'passed\s*\Z', text(due)):
        return 'overdue'
    day, today = date_of(due), date_of(as_of)
    if day is None or today is None:
        return 'none'
    return 'today' if day == today else 'dated' if day > today else 'overdue'


def days_of(c, as_of):
    return days_from_due(c.get('due'), as_of) if c.get('days') is None else number(c['days'])


def inbound_days(n):
    """(label, tone). Tone is late from 5 days, mid below that, ok when not overdue."""
    if n <= 0:
        return 'Not overdue', 'ok'
    return plural(n, 'day'), 'late' if n >= 5 else 'mid'


def waiting_days(n):
    return plural(n, 'day'), 'late' if n >= 8 else 'mid' if n >= 4 else 'ok'


# ---- plain values of one card -------------------------------------------

def tags(c):
    out = ['VIP'] if flag(c.get('vip')) else []
    return out + ([f'Topic: {c["topic"]}'] if flag(c.get('topic')) else [])


def updates_text(c):
    """Original, Latest, More and Also as (label, value) rows, one per line on the page. Empty fields are left out."""
    return [(label, text(c.get(key)).strip()) for label, key in
            (('Original', 'original'), ('Latest', 'latest'), ('More', 'more'), ('Also', 'also')) if has(c.get(key))]


def inbound_view(c, as_of):
    n = days_of(c, as_of)
    label, tone = inbound_days(n)
    return {'who': c.get('person'), 'subject': c.get('subject'), 'tags': tags(c), 'days': label, 'tone': tone, 'n': n,
            'ask_label': 'Ask', 'ask': c.get('ask'), 'why': c.get('why'),
            'line': [('Why', c.get('why')), ('Due', c.get('due'))],
            'grid': [('Action', c.get('action')), ('Confidence', c.get('confidence')), ('Ownership', c.get('ownership')), ('Messages', c.get('messages'))],
            'updates': updates_text(c), 'link': https_link(c.get('link')), 'due_state': due_state(c.get('due'), as_of)}


def waiting_view(c):
    n = number(c.get('daysWaiting'))
    label, tone = waiting_days(n)
    line = [('Follow-up', c.get('followUp'))] + ([('Responses', c.get('responses'))] if has(c.get('responses')) else [])
    grid = [('Sent', c.get('sent')), ('Staleness', c.get('staleness')), ('Days waiting', n)] + ([('Responses', c.get('responses'))] if has(c.get('responses')) else [])
    return {'who': c.get('recipients'), 'subject': c.get('subject'), 'tags': tags(c), 'days': label, 'tone': tone, 'n': n,
            'ask_label': 'You asked', 'ask': c.get('asked'), 'why': c.get('why'), 'line': line, 'grid': grid,
            'updates': '', 'link': https_link(c.get('link')), 'due_state': 'none'}


def view_of(key, c, as_of):
    return waiting_view(c) if key == 'waiting' else inbound_view(c, as_of)


def commit_view(r, kind):
    who = text(r.get('who'))
    return {'badge': initials(who) if who else '?', 'who': who, 'what': demark(r.get('what')), 'due': text(r.get('due')),
            'status': text(r.get('status')), 'overdue': flag(r.get('overdue')), 'role': 'You owe' if kind == 'mine' else 'Owes you', 'kind': kind}


def meeting_views(m):
    out = []
    for pending, entries in ((False, m['entries']), (True, m['unsummarized'])):
        for entry in entries:
            first, *rest = text(entry).split('\n')
            link = ''
            for line in list(rest):
                if line.strip().lower().startswith('link:'):
                    link = https_link(line.strip()[5:])
                    rest.remove(line)
            cut = first.rfind(', ')
            title, when = (first, '') if cut == -1 else (first[:cut], first[cut + 2:])
            out.append({'rank': len(out) + 1, 'title': demark(title), 'time': demark(when), 'notes': [demark(x) for x in rest if demark(x).strip()], 'pending': pending, 'link': link})
    return out


EXCLUDED_LABELS = {'IGNORED': 'Ignored', 'AUTO': 'Automated', 'ACK': 'Acknowledged', 'INFO': 'No ask', 'DUP': 'Duplicate', 'REPLIED': 'Replied', 'LATER': 'Hidden by setting'}


def excluded_views(data):
    """The list "Left out of this brief": the mail the run saw and did not turn into a card. The gate writes it into board.json,
    never the model. Each row has subject, sender, a label, the reason and the Outlook link (https only)."""
    rows = data.get('excluded')
    if not isinstance(rows, list):
        return []
    return [{'subject': text(r.get('subject')), 'from': text(r.get('from')), 'label': EXCLUDED_LABELS.get(text(r.get('code')).upper(), 'Left out'),
             'reason': text(r.get('reason')), 'link': https_link(r.get('link'))} for r in rows if isinstance(r, dict)]


def highlight_points(line):
    """Split the Highlights sentence into one point per clause. Every point is shown as a bullet."""
    return [s.strip().rstrip('.') for s in text(line).split('. ') if s.strip()]


def vip_pills(line):
    """Split the agent-written VIP and topics line into pills. Splits on "|" and, defensively, at each new
    VIP: or TOPIC: entry even when the model wrote them run together with no separator."""
    parts = re.split(r'\s*\|\s*|\s+(?=(?:VIP|TOPIC):)', text(line).strip())
    return [s.strip() for s in parts if s.strip()]


# ---- KPI tiles ----------------------------------------------------------

def kpis(data, lists):
    """The four tiles under the title, computed here so the model never counts. Each tile has label, value, unit, tone and the
    section key it points to. Morning and end-of-day have different sets."""
    as_of = data.get('asOf')
    must, wait = lists['must'], lists['waiting']
    oldest = max([0] + [days_of(c, as_of) for c in must])
    longest = max([0] + [number(c.get('daysWaiting')) for c in wait])
    due_in = [k for k in ('must', 'waitingYou', 'review') if any(due_state(c.get('due'), as_of) == 'today' for c in lists[k])]
    due_today = sum(1 for k in ('must', 'waitingYou', 'review') for c in lists[k] if due_state(c.get('due'), as_of) == 'today')

    def tile(label, value, tone, target, unit='', calc=''):
        # calc tells the chat page how to recount the tile after an Ignore: sec:<key>, max:<key> or due:<state>
        return {'label': label, 'value': value, 'unit': unit, 'tone': tone, 'target': target, 'calc': calc}
    if data.get('mode') == 'end-of-day':
        return [tile('Must do overdue', len(must), 'bad', 'must', calc='sec:must'), tile('Overdue sent asks', len(wait), 'warn', 'waiting', calc='sec:waiting'),
                tile('Oldest overdue', oldest, 'bad', 'must', 'days', 'max:must'), tile('Longest wait', longest, 'blue', 'waiting', 'days', 'max:waiting')]
    return [tile('Must do today', len(must), 'bad', 'must', calc='sec:must'), tile('Due today', due_today, 'blue', due_in[0] if due_in else 'must', calc='due:today'),
            tile('Waiting on others', len(wait), 'warn', 'waiting', calc='sec:waiting'), tile('Oldest overdue', oldest, 'bad', 'must', 'days', 'max:must')]


# ---- validation ---------------------------------------------------------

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
