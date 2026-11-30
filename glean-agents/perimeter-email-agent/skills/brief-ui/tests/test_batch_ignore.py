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
    return dict(mode='morning', asOf='Oct 23, 2026',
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
