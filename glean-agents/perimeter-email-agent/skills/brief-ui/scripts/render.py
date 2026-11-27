#!/usr/bin/env python3
"""Unified Outlook action board renderer.

Usage: python3 render.py <board.json> <out.html> --mode email|chat [--ignore N[,N] | --undo N]
Writes the HTML file (UTF-8), prints one line of JSON with the counts, exits 0.
A structural error prints "error: <path>: <message>" to stderr and exits 2.
email mode is the email-safe brief. chat mode (added in a later task) is the interactive canvas board.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import components as co  # noqa: E402


def body_sections(data):
    """The shared board body: the four sections, Commitments and Meeting prep, built from the components."""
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


def render(data, mode):
    if mode == 'email':
        return render_email(data)
    if mode == 'chat':
        raise co.StructuralError('mode-arg', 'chat mode not implemented yet')
    raise co.StructuralError('mode-arg', f'unknown --mode {mode}')


def main(argv):
    args = argv[1:]
    mode = 'email'
    positional = []
    i = 0
    while i < len(args):
        if args[i] == '--mode':
            if i + 1 < len(args):
                mode = args[i + 1]
            i += 2
            continue
        if args[i] in ('--ignore', '--undo'):
            i += 2
            continue
        positional.append(args[i])
        i += 1
    if len(positional) != 2:
        print('usage: render.py <board.json> <out.html> --mode email|chat', file=sys.stderr)
        return 2
    source, target = positional
    try:
        with open(source, encoding='utf-8') as f:
            data = json.load(f)
        html, summary = render(data, mode)
    except (OSError, ValueError) as e:
        print(f'error: {source}: {e}', file=sys.stderr)
        return 2
    except co.StructuralError as e:
        print(f'error: {e}', file=sys.stderr)
        return 2
    with open(target, 'w', encoding='utf-8', newline='') as f:
        f.write(html)
    print(json.dumps(summary, separators=(',', ':')))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
