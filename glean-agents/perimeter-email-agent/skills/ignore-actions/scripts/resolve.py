#!/usr/bin/env python3
"""Message ids for the cards of the board on screen, so Ignore needs no mailbox search.

Usage: python3 resolve.py N[,N...]
Reads /home/user/output/board.json and the List messages results that the run saved, and prints one line of JSON:
{"items": [{"n", "subject", "found", "already", "messages": [{"id", "categories"}]}], "files": N}
N is the card number of the board (order must, waitingYou, waiting, review, the same as the board script prints).
messages holds the key message of the card (the newest of its conversation) and the unmarked twins of the same ask (same subject, sender and day).
A message that already has the category Brief: Ignored is left out and already is true. found is false when the saved results do not hold the conversation,
then the slow search of the skill is the fallback. Nothing is written or sent.
"""
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ignore_filter as f  # noqa: E402

BOARD = '/home/user/output/board.json'
KEYS = ('must', 'waitingYou', 'waiting', 'review')


def norm(subject):
    return re.sub(r'^\s*((re|fw|fwd)\s*:\s*)+', '', str(subject or ''), flags=re.I).strip().lower()


def numbered(board):
    out = []
    for key in KEYS:
        out += [c for c in board.get(key) or [] if isinstance(c, dict)]
    return out


def conversation(card, by_cid, by_subject):
    cid = str(card.get('cid') or '')
    if cid and cid in by_cid:
        return by_cid[cid]
    cids = by_subject.get(norm(card.get('subject')), set())
    return by_cid[next(iter(cids))] if len(cids) == 1 else None


def resolve(board, mail, ns):
    by_cid, by_subject = {}, {}
    for m in mail:
        cid = str(m.get('conversationId'))
        by_cid.setdefault(cid, []).append(m)
        by_subject.setdefault(norm(m.get('subject')), set()).add(cid)
    cards = numbered(board)
    items = []
    for n in ns:
        card = cards[n - 1] if 1 <= n <= len(cards) else None
        item = {'n': n, 'subject': str((card or {}).get('subject') or ''), 'found': False, 'already': False, 'messages': []}
        msgs = conversation(card, by_cid, by_subject) if card else None
        if msgs:
            key = max(msgs, key=f.when)
            twin = (str(key.get('subject') or '').strip().lower(), f.address(key), f.when(key)[:10])
            group = [key] + [m for cid, ms in by_cid.items() for m in [max(ms, key=f.when)]
                             if m is not key and (str(m.get('subject') or '').strip().lower(), f.address(m), f.when(m)[:10]) == twin]
            item['found'] = True
            item['already'] = all(f.marked(m) for m in group)
            item['messages'] = [{'id': str(m.get('id')), 'categories': m.get('categories') or []} for m in group if not f.marked(m)]
        items.append(item)
    return items


def main(argv):
    try:
        ns = sorted({int(x) for x in (argv[1] if len(argv) > 1 else '').split(',')})
    except ValueError:
        ns = []
    if not ns or ns[0] < 1:
        print('error: usage: resolve.py N[,N...] with whole numbers from 1', file=sys.stderr)
        return 2
    pattern = os.environ.get('RESOLVE_MAIL_GLOB', f.MAIL_GLOB)
    try:
        with open(os.environ.get('RESOLVE_BOARD', BOARD), encoding='utf-8') as fh:
            board = json.load(fh)
    except (OSError, ValueError) as e:
        print(f'error: board.json: {e}', file=sys.stderr)
        return 2
    out = {'items': resolve(board, f.load_mail(pattern), ns), 'files': len(glob.glob(pattern))}
    print(json.dumps(out, ensure_ascii=False, separators=(',', ':')))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
