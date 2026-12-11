import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, '..', 'scripts')
RENDER = os.path.join(SCRIPTS, 'render.py')


def card(subject, **over):
    base = dict(person='P', subject=subject, ask='Confirm.', action='Reply.', confidence='High', ownership='Direct',
                messages='1', why='Direct ask.', due='Oct 16, 2026, passed')
    base.update(over)
    return base


def board7():
    return dict(asOf='Oct 23, 2026',
                must=[card('S1'), card('S2'), card('S3'), card('S4')],
                waitingYou=[], waiting=[],
                review=[card('S5'), card('S6'), card('S7')],
                commitments=dict(mine=[], others=[]), meetings=dict(entries=[], unsummarized=[]),
                notes=[], summary='ok', ignored=[], hidden=0)


def run(data, *extra):
    d = tempfile.mkdtemp()
    src, out = os.path.join(d, 'board.json'), os.path.join(d, 'board.html')
    with open(src, 'w', encoding='utf-8') as f:
        json.dump(data, f)
    env = dict(os.environ, BOARD_WIDGET_MAIL_GLOB=os.path.join(d, 'no_*.json'), BOARD_WIDGET_GATE=os.path.join(d, 'no.py'))
    proc = subprocess.run([sys.executable, '-I', RENDER, src, out, '--mode', 'chat', *extra], capture_output=True, text=True, env=env)
    summary = json.loads(proc.stdout) if proc.returncode == 0 else None
    with open(src, encoding='utf-8') as fh:
        after = json.load(fh)
    return proc, summary, after


class BatchIgnore(unittest.TestCase):
    def test_distinct_three_removed_once(self):
        proc, summary, after = run(board7(), '--ignore', '2,5,7')
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(summary['cards'], 4)
        self.assertEqual(len(after['must']), 3)
        self.assertEqual(len(after['review']), 1)
        self.assertEqual(after['hidden'], 3)
        self.assertEqual(len(after['ignored']), 3)
        subjects = {c['subject'] for c in after['must'] + after['review']}
        self.assertEqual(subjects, {'S1', 'S3', 'S4', 'S6'})

    def test_out_of_range_reported_still_applies(self):
        proc, summary, after = run(board7(), '--ignore', '2,99')
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn('99', proc.stderr)
        self.assertEqual(len(after['must']), 3)
        self.assertEqual(after['hidden'], 1)

    def test_repeated_number_removed_once(self):
        proc, summary, after = run(board7(), '--ignore', '3,3')
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(after['hidden'], 1)
        self.assertEqual(len(after['must']), 3)

    def test_bulk_undo_restores_several_rows_and_renumbers_the_rest(self):
        _, _, after = run(board7(), '--ignore', '1,3,5,7')
        self.assertEqual([r['n'] for r in after['ignored']], [1, 2, 3, 4])
        proc, summary, restored = run(after, '--undo', '1,3')
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(summary['cards'], 5)
        self.assertEqual(restored['hidden'], 2)
        self.assertEqual([(r['n'], r['subject']) for r in restored['ignored']], [(1, 'S3'), (2, 'S7')])
        self.assertEqual(sorted(c['subject'] for c in restored['must'] + restored['review']), ['S1', 'S2', 'S4', 'S5', 'S6'])

    def test_bulk_undo_skips_an_unknown_row_and_reports_it(self):
        _, _, after = run(board7(), '--ignore', '1,2')
        proc, summary, restored = run(after, '--undo', '1,9')
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn('9', proc.stderr)
        self.assertEqual((restored['hidden'], len(restored['ignored'])), (1, 1))


if __name__ == '__main__':
    unittest.main()


def board_with_commitments():
    b = board7()
    b['commitments'] = dict(
        mine=[dict(who='Dan Lee', what='Ship the deck', due='Oct 24', status='Open', cid='M1', link='https://x/1'),
              dict(who='Eve Fox', what='Send the plan', due='Oct 25', status='Open', cid='M2', link='https://x/2')],
        others=[dict(who='Ravi Rao', what='Approve the budget', due='Oct 26', status='Open', cid='O1', link='https://x/3')])
    return b


class CommitmentIgnore(unittest.TestCase):
    """Commitment rows are numbered after the cards (7 cards here, so the rows are 8, 9 and 10) and ignored like a card."""

    def test_a_commitment_row_is_numbered_after_the_cards(self):
        _, summary, _ = run(board_with_commitments())
        self.assertEqual([x['n'] for x in summary['numbers']][-3:], [8, 9, 10])
        self.assertEqual([x['subject'] for x in summary['numbers']][-3:], ['Ship the deck', 'Send the plan', 'Approve the budget'])

    def test_ignore_takes_a_commitment_out_and_undo_puts_it_back_in_place(self):
        before = board_with_commitments()
        proc, _, after = run(before, '--ignore', '9')
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual([r['what'] for r in after['commitments']['mine']], ['Ship the deck'])
        self.assertEqual(after['hidden'], 1)
        self.assertEqual([r['subject'] for r in after['ignored']], ['Send the plan'])
        proc, _, restored = run(after, '--undo', '1')
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(restored['commitments'], before['commitments'])
        self.assertEqual(restored['hidden'], 0)

    def test_a_card_and_a_commitment_can_be_ignored_together(self):
        proc, _, after = run(board_with_commitments(), '--ignore', '1,10')
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(len(after['must']), 3)
        self.assertEqual(after['commitments']['others'], [])
        self.assertEqual(after['hidden'], 2)

    def test_a_completed_commitment_has_no_number(self):
        b = board_with_commitments()
        b['commitments']['mine'][0]['status'] = 'Completed'
        _, summary, _ = run(b)
        self.assertEqual([x['n'] for x in summary['numbers']][-2:], [8, 9])

    def test_a_commitment_without_cid_is_numbered_so_numbers_stay_stable(self):
        b = board_with_commitments()
        del b['commitments']['mine'][0]['cid']
        _, summary, _ = run(b)
        self.assertEqual([x['n'] for x in summary['numbers']][-3:], [8, 9, 10])
