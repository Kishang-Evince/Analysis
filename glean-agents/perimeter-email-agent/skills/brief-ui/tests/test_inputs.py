import datetime
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, '..', 'scripts')
RENDER = os.path.join(SCRIPTS, 'render.py')
sys.path.insert(0, SCRIPTS)
import components as co  # noqa: E402


def board(**over):
    base = dict(mode='morning', must=[dict(person='P', subject='S', ask='A', why='w', due='Oct 1, 2026')],
                waitingYou=[], waiting=[], review=[], commitments=dict(mine=[], others=[]),
                meetings=dict(entries=[], unsummarized=[]), notes=[], summary='ok', ignored=[], hidden=0)
    base.update(over)
    return base


def run(data, mode):
    d = tempfile.mkdtemp()
    src, out = os.path.join(d, 'b.json'), os.path.join(d, 'b.html')
    with open(src, 'w', encoding='utf-8') as f:
        json.dump(data, f)
    env = dict(os.environ, BOARD_WIDGET_MAIL_GLOB=os.path.join(d, 'no_*.json'), BOARD_WIDGET_GATE=os.path.join(d, 'no.py'))
    proc = subprocess.run([sys.executable, '-I', RENDER, src, out, '--mode', mode], capture_output=True, text=True, env=env)
    html = None
    if os.path.exists(out):
        with open(out, encoding='utf-8') as fh:
            html = fh.read()
    return proc, html


class Inputs(unittest.TestCase):
    def test_check_rejects_weekly(self):
        with self.assertRaises(co.StructuralError):
            co.check({'mode': 'weekly', 'must': []})

    def test_asof_defaults_to_today_email(self):
        proc, html = run(board(), 'email')
        self.assertEqual(proc.returncode, 0, proc.stderr)
        today = datetime.date.today()
        self.assertIn(today.strftime('%b'), html)
        self.assertIn(str(today.year), html)
        self.assertNotIn('as of not given', html)
        self.assertNotIn('brief, not given', html)

    def test_asof_defaults_to_today_chat(self):
        proc, html = run(board(), 'chat')
        self.assertEqual(proc.returncode, 0, proc.stderr)
        today = datetime.date.today()
        self.assertIn(today.strftime('%b'), html)
        self.assertIn(str(today.year), html)


if __name__ == '__main__':
    unittest.main()
