#!/usr/bin/env python3
"""Completeness gate for the Outlook action board.

Usage: python3 board_gate.py
Run it after board.json is written and before the board is drawn. It takes the triage table of the saved List messages results
(the same I1, I2 ... and W1, W2 ... labels as triage.py) and checks that every row is accounted for:
a card in board.json (matched by cid), the category Brief: Ignored on the newest message, or a written reason for the label in classified.json
(a JSON object like {"I3": "newsletter, no ask"}). Prints "ok N of N rows accounted" and exits 0, or "missing M of N rows" with one line label|subject
per missing row and exits 1. Exits 2 when board.json is missing. It judges nothing, it only finds rows that nobody looked at.
Nothing is written or sent.
"""
import datetime
import glob
import re
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import triage as t  # noqa: E402

BOARD = '/home/user/output/board.json'
CLASSIFIED = '/home/user/output/classified.json'
SECTIONS = ('must', 'waitingYou', 'waiting', 'review')
IGNORED = 'Brief: Ignored'


def card_cids(board):
    """Conversation ids of every card in board.json, including the cards of items ignored in this chat."""
    cids = set()
    for key in SECTIONS:
        for c in board.get(key) or []:
            if isinstance(c, dict) and c.get('cid'):
                cids.add(str(c['cid']))
    for row in board.get('ignored') or []:
        for saved in (row.get('cards') or []) if isinstance(row, dict) else []:
            card = saved.get('card') if isinstance(saved, dict) else None
            if isinstance(card, dict) and card.get('cid'):
                cids.add(str(card['cid']))
    return cids


def labelled(result):
    """[(label, row)] in the order of the triage table: I rows first, then W rows."""
    return ([(f'I{i}', r) for i, r in enumerate(result['conversations'], 1)] +
            [(f'W{i}', r) for i, r in enumerate(result['awaiting'], 1)])


MIN_REASON_CHARS = 15
MIN_REASON_WORDS = 3
MAX_SHARED_REASON = 3
WEAK = ' (reason too short or repeated)'
CODES = ('AUTO', 'ACK', 'INFO', 'DUP', 'REPLIED', 'LATER', 'KEPT', 'NOPROMISE', 'NOASK')
PROMISE_CODES = ('KEPT', 'NOPROMISE')
# the script already drops negated and conditional ("if", "unless") promises, so a promise it counts that waits on a time or event
# ("once they are final", "after the review") is still a promise. NOPROMISE may not be justified by that wait.
WAIT_EXCUSE = re.compile(r"\b(condition(al|ed)?|once|until|after|depends|depending|pending|tied to|not (yet )?final|when ready|later)\b", re.I)
NOPROMISE_NOTE = (' (a promise that waits on a time or event is still a promise: give it a commitment row with the due '
                  'No due date (tied to: the words), NOPROMISE is for a line that promises nothing or promises someone else)')


def nopromise_ok(reason):
    return code_of(reason) != 'NOPROMISE' or not WAIT_EXCUSE.search(str(reason).partition(':')[2])
LATER_NOTE = ' (LATER is only for a board that hides sections on purpose: end-of-day, a FOCUS other than full board, or a SHOW_ setting of no. Set partial to true in board.json then)'
ASK_WORDS = {'request', 'requests', 'requested', 'ask', 'asks', 'asked', 'asking'}
NEGATORS = {'no', 'not', 'without', 'nothing', 'any', 'never'}
REQUEST_NOTE = ' (this reason names a request or an ask, so the row needs a card)'
CODE_NOTE = ' (start the reason with a code: ACK, INFO, DUP, REPLIED or LATER, then a colon)'
INBOUND_ASK_NOTE = ' (this mail asks you for something, it needs a card, or NOASK: <words> when nothing is really asked of you)'
SENT_ASK_NOTE = ' (this sent mail asks for something and has no reply yet, it needs a Waiting on others card, or NOASK: <words> when nothing is really asked)'
CUT_NOTE = ' (the preview was cut off, read the full message with Get email message and save its text in bodies.json under this label, then run the gate again)'


def norm(reason):
    return ' '.join(str(reason or '').lower().split())


def weak_labels(classified):
    """Labels whose reason is too short (under 15 characters or 3 words) or is the same words as the reason of more than 3 rows."""
    counts = {}
    for reason in classified.values():
        if norm(reason):
            counts[norm(reason)] = counts.get(norm(reason), 0) + 1
    return {label for label, reason in classified.items() if norm(reason) and (
        len(norm(reason)) < MIN_REASON_CHARS or len(norm(reason).split()) < MIN_REASON_WORDS or counts[norm(reason)] > MAX_SHARED_REASON)}


def code_of(reason):
    head, sep, _ = str(reason or '').partition(':')
    return head.strip().upper() if sep else ''


def is_scoped(board):
    """True when the board leaves sections out on purpose (end-of-day mode, or partial set to true in board.json)."""
    return board.get('mode') == 'end-of-day' or board.get('partial') is True


def code_problem(row, reason, scoped=False):
    """A note when the code of the reason does not fit the facts of the row, else ''. ACK and INFO are the model's judgment, the rest is checkable."""
    code = code_of(reason)
    if code not in CODES:
        return CODE_NOTE
    if code == 'LATER' and not scoped:
        return LATER_NOTE
    if code == 'AUTO' and not row.get('auto'):
        return ' (AUTO needs an automated sender or an automatic reply, this row is human)'
    if code == 'DUP' and not row.get('sameSubjectAs'):
        return ' (DUP needs another conversation with the same subject, this row has none)'
    if code == 'DUP' and 'sameSenderAs' in row and not row['sameSenderAs']:
        return ' (DUP needs the same subject from the same sender, a different person asking is its own ask and needs a card)'
    if code == 'REPLIED' and not (row.get('sentAfter') or row.get('repliesAfter')):
        return ' (REPLIED needs a sent message after the newest mail, this row has none)'
    if code in PROMISE_CODES and not row.get('promises'):
        return ' (KEPT and NOPROMISE are only for a line with promises, give this line a card or another code)'
    if code in ('ACK', 'INFO') and row.get('asks'):
        if 'from' in row:
            if row.get('direct', True) and not row.get('sentAfter'):
                return INBOUND_ASK_NOTE
        elif not row.get('repliesAfter'):
            return SENT_ASK_NOTE
    if code in ('INFO',) + PROMISE_CODES and row.get('previewCut') and not row.get('readFull'):
        return CUT_NOTE
    if not nopromise_ok(reason):
        return NOPROMISE_NOTE
    if code in ('ACK', 'INFO'):
        words = [w.strip('.,;!?').lower() for w in str(reason).partition(':')[2].split()]
        for i, w in enumerate(words):
            if w in ASK_WORDS and not NEGATORS.intersection(words[max(0, i - 2):i + 2]):
                return REQUEST_NOTE
    return ''


def missing(result, cids, classified, scoped=False, accounted=frozenset()):
    """[(label, subject)] of the rows that are no card, not ignored and have no usable written reason. A weak reason adds a note to the subject."""
    weak = weak_labels(classified)
    gaps = []
    for label, row in labelled(result):
        if row['cid'] in cids or label in accounted or IGNORED in row.get('categories', []) or row.get('auto'):
            continue
        if not norm(classified.get(label)):
            gaps.append((label, row['subject']))
        elif code_problem(row, classified[label], scoped):
            gaps.append((label, row['subject'] + code_problem(row, classified[label], scoped)))
        elif label in weak:
            gaps.append((label, row['subject'] + WEAK))
    return gaps


def automated_cards(result, cids):
    """[(label, subject)] of cards written for automated mail (no-reply sender, newsletter, automatic reply). Such rows are noise, never a card."""
    return [(label, row['subject']) for label, row in labelled(result) if row.get('auto') and row['cid'] in cids]


def commitment_counts(board):
    """{'mine': {cid: rows}, 'others': {cid: rows}}, how many commitment rows board.json holds for each thread."""
    counts = {'mine': {}, 'others': {}}
    c = board.get('commitments') if isinstance(board, dict) else None
    for kind in counts:
        for r in (c.get(kind) or []) if isinstance(c, dict) else []:
            if isinstance(r, dict) and r.get('cid'):
                counts[kind][str(r['cid'])] = counts[kind].get(str(r['cid']), 0) + 1
    return counts


def commitment_gaps(result, board, classified):
    """[(label, subject and note)] for every promise the triage found that has no commitment row of its own, and every commitment row
    that names the user as the other person. A sent row is checked against Mine, an inbound row against Others owe me.
    A KEPT reason for the label (kept or withdrawn later in the thread) clears it."""
    counts, gaps = commitment_counts(board), []
    for label, row in labelled(result):
        n = len(row.get('promises') or [])
        reason = classified.get(label)
        if n and code_of(reason) == 'NOPROMISE' and not nopromise_ok(reason):
            # a carded line is not checked by missing(), so a weak NOPROMISE on it is caught here
            gaps.append((label, f"{row['subject']}{NOPROMISE_NOTE}"))
            continue
        if not n or row.get('auto') or IGNORED in (row.get('categories') or []) or code_of(reason) in PROMISE_CODES:
            continue
        have = counts['mine' if label.startswith('W') else 'others'].get(row['cid'], 0)
        if have == n:
            continue
        promised = f"{n} promise{'s' if n != 1 else ''}"
        rows = f"{have} commitment row{'s' if have != 1 else ''}"
        note = (f'{promised}, no commitment row with this cid' if not have else
                f'{promised}, {rows}, write one row per promise' if have < n else
                f'{promised}, {rows}, write exactly one row per promise')
        gaps.append((label, f"{row['subject']} ({note})"))
    me = str(result.get('me_name') or '').strip().lower()
    c = board.get('commitments') if isinstance(board, dict) else None
    if isinstance(c, dict):
        labels = {row['cid']: label for label, row in labelled(result)}
        for kind in ('mine', 'others'):
            for r in c.get(kind) or []:
                who = str(r.get('who') or '').strip() if isinstance(r, dict) else ''
                where = labels.get(str(r.get('cid')), 'commitment') if isinstance(r, dict) else 'commitment'
                if me and who.lower() == me:
                    gaps.append((where, f"{r.get('what') or ''} (who is the user, name the other person)"))
                elif '@' in who:
                    gaps.append((where, f"{r.get('what') or ''} (who is an email address, write the person's name)"))
    return gaps


def promise_cids(result, board):
    """The threads whose promises are on commitment rows: a sent line with promises on Mine, an inbound line with promises on Others owe me."""
    counts, out = commitment_counts(board), set()
    for label, row in labelled(result):
        if row.get('promises') and row['cid'] in counts['mine' if label.startswith('W') else 'others']:
            out.add(row['cid'])
    return out


def address_name_gaps(board):
    """[('card', subject and note)] for every card whose person (or recipients, for a sent request) is an email address, not a name."""
    gaps = []
    for key, who in (('must', 'person'), ('waitingYou', 'person'), ('review', 'person'), ('waiting', 'recipients')):
        for c in (board.get(key) or []) if isinstance(board, dict) else []:
            if isinstance(c, dict) and '@' in str(c.get(who) or ''):
                gaps.append(('card', f"{c.get('subject') or ''} (the name is an email address, write the person's name)"))
    return gaps


def responses_gaps(board):
    """[('card', subject and note)] for every Waiting on others card without its Responses line (who replied, who is still waiting)."""
    return [('card', f"{c.get('subject') or ''} (no responses, write who replied and who is still waiting)")
            for c in (board.get('waiting') or []) if isinstance(c, dict) and not str(c.get('responses') or '').strip()] if isinstance(board, dict) else []


MONTHS = {m: i for i, m in enumerate(('Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'), 1)}


def day_of(value):
    """The first "Dec 4, 2026" style date in a text as a date, None when there is none."""
    m = re.search(r'\b([A-Z][a-z]{2}) (\d{1,2}), (\d{4})', str(value or ''))
    try:
        return datetime.date(int(m.group(3)), MONTHS[m.group(1)], int(m.group(2))) if m and m.group(1) in MONTHS else None
    except ValueError:
        return None


def due_now_gaps(board):
    """[('card', subject and note)] for every Waiting on your response card that is due today or overdue in morning mode. It belongs in
    Must do today. End-of-day mode and a board without asOf are not checked."""
    if not isinstance(board, dict) or board.get('mode') == 'end-of-day' or day_of(board.get('asOf')) is None:
        return []
    today, gaps = day_of(board.get('asOf')), []
    for c in board.get('waitingYou') or []:
        if not isinstance(c, dict):
            continue
        due = str(c.get('due') or '')
        day = day_of(due)
        if re.search(r'passed\s*\Z', due) or (day is not None and day <= today):
            gaps.append(('card', f"{c.get('subject') or ''} (due today or overdue, move this card from waitingYou to must)"))
    return gaps


def due_kind(due):
    """date when the due names a real date, none when it is plainly No due date, '' for anything else (tied to, urgent, Meeting not found)."""
    due = str(due or '').strip()
    if day_of(due) is not None:
        return 'date'
    return 'none' if due.rstrip('.').strip().lower() in ('no due date', 'not given', '') else ''


def due_gaps(result, board):
    """[(label, subject and note)] where a due date is not backed by the mail: a card or commitment row with a real date whose mail (or
    promise sentence) names no date, and a plain No due date where the mail names one. A cut preview without its saved full text is
    checked only for the second case, the date may sit past the cut."""
    if not isinstance(board, dict):
        return []
    gaps, rows = [], {}
    for label, row in labelled(result):
        rows.setdefault(row['cid'], (label, row))
    for key in ('must', 'waitingYou', 'review'):
        for c in board.get(key) or []:
            if not isinstance(c, dict) or str(c.get('cid')) not in rows:
                continue
            label, row = rows[str(c['cid'])]
            if 'dated' not in row:
                continue
            kind, whole = due_kind(c.get('due')), not row.get('previewCut') or row.get('readFull')
            if kind == 'date' and not row['dated'] and whole:
                gaps.append((label, f"{c.get('subject') or ''} (due {c.get('due')} but the mail names no date, write No due date)"))
            elif kind == 'none' and row['dated']:
                gaps.append((label, f"{c.get('subject') or ''} (the mail names a due date or time, resolve it to a date or write No due date (tied to: the words))"))
    commits = board.get('commitments') if isinstance(board.get('commitments'), dict) else {}
    for kind_key in ('mine', 'others'):
        for r in commits.get(kind_key) or []:
            if not isinstance(r, dict) or str(r.get('cid')) not in rows:
                continue
            label, row = rows[str(r['cid'])]
            promises = row.get('promises') or []
            if not promises:
                continue
            dated = [t.has_date(p) for p in promises]
            kind = due_kind(r.get('due'))
            if kind == 'date' and not any(dated):
                gaps.append((label, f"{r.get('what') or ''} (due {r.get('due')} but the promise names no date, write No due date)"))
            elif kind == 'none' and all(dated):
                gaps.append((label, f"{r.get('what') or ''} (the promise names a due date, resolve it to a date)"))
    return gaps


def promise_labels(result, board):
    """The sent lines (W labels) whose promise is on a Mine row. They need no other reason. An inbound line in the same thread still
    needs a card or a reason, because a thread can hold an ask as well as a promise."""
    counts = commitment_counts(board)
    return {label for label, row in labelled(result) if label.startswith('W') and row.get('promises') and row['cid'] in counts['mine']}


def excluded(result, cids, classified, commit_cids=frozenset()):
    """The rows that have no card, for the list "Left out of this brief": subject, sender (the recipients for a sent row), a code, the reason and the Outlook link.
    The reason is the written one from classified.json without its code. Ignored mail and automated mail need no written reason."""
    out = []
    for label, row in labelled(result):
        if row['cid'] in cids:
            continue
        if IGNORED in (row.get('categories') or []):
            code, reason = 'IGNORED', 'Ignored earlier'
        elif row.get('auto'):
            code, reason = 'AUTO', 'Automated mail'
        elif label.startswith('W') and row['cid'] in commit_cids:
            # only a sent line is listed as In Commitments, an inbound line keeps its own reason so a missed ask stays visible
            code, reason = 'COMMIT', 'Tracked under Commitments'
        else:
            raw = str(classified.get(label) or '').strip()
            code = code_of(raw) or ''
            reason = raw.split(':', 1)[1].strip() if ':' in raw else (raw or 'Left out')
        who = row.get('from') if 'from' in row else ', '.join(row.get('to') or [])
        out.append({'subject': row['subject'], 'from': who or '', 'code': code, 'reason': reason, 'link': row.get('link') or ''})
    return out


def write_excluded(path, board, rows):
    board['excluded'] = rows
    with open(path, 'w', encoding='utf-8', newline='') as fh:
        json.dump(board, fh, ensure_ascii=False)


def load_json(path):
    try:
        with open(path, encoding='utf-8') as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def main():
    board = load_json(os.environ.get('BOARD_GATE_BOARD', BOARD))
    if board is None:
        print('no board.json found, write the board first')
        return 2
    pattern = os.environ.get('TRIAGE_MAIL_GLOB', t.MAIL_GLOB)
    if not glob.glob(pattern):
        print('ok no saved mail')
        return 0
    result = t.triage(t.load_mail(pattern), bodies=t.load_bodies(os.environ.get('TRIAGE_BODIES', t.BODIES)))
    cut = t.unpaged(pattern)
    if cut:
        print(f'mailbox not complete, {len(cut)} List messages results are full')
        for kind, n in cut:
            print(f'{kind}|{n} messages, the page limit')
        print('Call List messages again for each one with the same filters and the returned next_page_token as page_token, until no token comes back, '
              'then run the triage and the gate again. If paging is not possible, write the truncated note and go on.')
        return 1
    classified = load_json(os.environ.get('BOARD_GATE_CLASSIFIED', CLASSIFIED)) or {}
    total = len(labelled(result))
    cids = card_cids(board)
    commit_cids = promise_cids(result, board)
    gaps = missing(result, cids, classified, is_scoped(board), promise_labels(result, board))
    noise = automated_cards(result, cids)
    if noise:
        print(f'refused {len(noise)} cards for automated mail')
        for label, subject in noise:
            print(f'{label}|{t.clean(subject)}')
        print('Take these cards out of board.json (an automated row needs no card and no reason), then run the gate again.')
        return 1
    if gaps:
        print(f'missing {len(gaps)} of {total} rows')
        for label, subject in gaps:
            print(f'{label}|{t.clean(subject)}')
        print('Give each one a card or a reason that starts with a code (ACK, INFO, DUP, REPLIED or LATER) in classified.json, then run the gate again.')
        return 1
    names = address_name_gaps(board)
    if names:
        print(f'names need work on {len(names)} cards')
        for label, subject in names:
            print(f'{label}|{t.clean(subject)}')
        print("Write each person's display name instead of the email address in board.json, then run the gate again.")
        return 1
    due_now = due_now_gaps(board)
    if due_now:
        print(f'sections need work on {len(due_now)} cards')
        for label, subject in due_now:
            print(f'{label}|{t.clean(subject)}')
        print('Move each of these cards from waitingYou to must in board.json (a card due today or overdue is Must do today), then run the gate again.')
        return 1
    dues = due_gaps(result, board)
    if dues:
        print(f'due dates need work on {len(dues)} rows')
        for label, subject in dues:
            print(f'{label}|{t.clean(subject)}')
        print('Fix the due of each one in board.json: a date only when the mail or promise names one, otherwise No due date, then run the gate again.')
        return 1
    answers = responses_gaps(board)
    if answers:
        print(f'responses missing on {len(answers)} waiting cards')
        for label, subject in answers:
            print(f'{label}|{t.clean(subject)}')
        print('Give each Waiting on others card its responses, such as "Replied: Bob Singh. Waiting: Carol Reyes." or "Replied: none. Waiting: Vendor Sales.", '
              'in board.json, then run the gate again.')
        return 1
    promises = commitment_gaps(result, board, classified)
    if promises:
        print(f'commitments need work on {len(promises)} rows')
        for label, subject in promises:
            print(f'{label}|{t.clean(subject)}')
        print('Write one commitment row per promise with the cid of its thread, or if the promise was kept or withdrawn later in the thread '
              'say so in classified.json as "KEPT: <words>" for that label, or "NOPROMISE: <words>" when the line holds no real promise, then run the gate again.')
        return 1
    write_excluded(os.environ.get('BOARD_GATE_BOARD', BOARD), board, excluded(result, cids, classified, commit_cids))
    print(f'ok {total} of {total} rows accounted')
    return 0


if __name__ == '__main__':
    sys.exit(main())
