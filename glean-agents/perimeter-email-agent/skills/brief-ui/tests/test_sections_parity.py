import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
RENDER = os.path.join(HERE, '..', 'scripts', 'render.py')


def board():
    return dict(mode='morning', asOf='Oct 23, 2026',
                must=[dict(person='P', subject='S', ask='A', why='w', due='Oct 1, 2026', original='O1', latest='L1', more='M1', also='A1')],
                waitingYou=[], waiting=[], review=[], notes=[], summary='ok', ignored=[], hidden=0,
                commitments=dict(mine=[dict(who='Dan Lee', what='**Ship** the deck', due='Oct 24', status='In progress')], others=[]),
                meetings=dict(entries=['Weekly sync, 10am\n- **open** point one'], unsummarized=[]))


def render(mode):
    d = tempfile.mkdtemp()
    src, out = os.path.join(d, 'b.json'), os.path.join(d, 'b.html')
    with open(src, 'w', encoding='utf-8') as f:
        json.dump(board(), f)
    env = dict(os.environ, BOARD_WIDGET_MAIL_GLOB=os.path.join(d, 'no_*.json'), BOARD_WIDGET_GATE=os.path.join(d, 'no.py'))
    proc = subprocess.run([sys.executable, '-I', RENDER, src, out, '--mode', mode], capture_output=True, text=True, env=env)
    with open(out, encoding='utf-8') as fh:
        return proc, fh.read()


class SectionsParity(unittest.TestCase):
    def test_both_modes_lay_out_commitments_and_meetings_without_markdown(self):
        for mode in ('chat', 'email'):
            proc, html = render(mode)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            for need in ('Ship the deck', 'Weekly sync', '10am', 'open point one'):
                self.assertIn(need, html, mode)
            self.assertNotIn('**', html, mode)
            self.assertNotIn('- open', html, mode)
            self.assertNotIn('<p>Weekly sync', html, mode)

    def test_both_modes_show_the_meta_as_one_labelled_row_each(self):
        for mode in ('chat', 'email'):
            _, html = render(mode)
            for label, value in (('Original', 'O1'), ('Latest', 'L1'), ('More', 'M1'), ('Also', 'A1')):
                self.assertRegex(html, rf'>{label}</b>(</td><td[^>]*>)?<span[^>]*>{value}<', f'{mode} {label}')
            self.assertNotIn('Original: O1', html, mode)
            for gone in ('Original ask', 'Latest update', 'More asks', 'Also waiting on'):
                self.assertNotIn(gone, html, mode)


if __name__ == '__main__':
    unittest.main()
