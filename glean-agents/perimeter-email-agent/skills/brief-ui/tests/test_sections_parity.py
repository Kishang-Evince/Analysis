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

MEET = {'entries': ['Weekly sync, 10am\n- **open** point one'], 'unsummarized': []}
COMMIT = {'mine': [dict(who='Dan Lee', what='**Ship** the deck', due='Oct 24', status='In progress')], 'others': []}


def chat_board():
    return dict(mode='morning', asOf='Oct 23, 2026', must=[], waitingYou=[], waiting=[], review=[],
                commitments=COMMIT, meetings=MEET, notes=[], summary='ok', ignored=[], hidden=0)


def run_chat(data):
    d = tempfile.mkdtemp()
    src, out = os.path.join(d, 'board.json'), os.path.join(d, 'board.html')
    with open(src, 'w', encoding='utf-8') as f:
        json.dump(data, f)
    env = dict(os.environ, BOARD_WIDGET_MAIL_GLOB=os.path.join(d, 'no_*.json'), BOARD_WIDGET_GATE=os.path.join(d, 'no.py'))
    proc = subprocess.run([sys.executable, '-I', RENDER, src, out, '--mode', 'chat'], capture_output=True, text=True, env=env)
    with open(out, encoding='utf-8') as fh:
        return proc, fh.read()


class SectionsParity(unittest.TestCase):
    def test_meetings_component_no_markdown(self):
        html = ''.join(co.meetings(MEET))
        self.assertIn('Weekly sync', html)
        self.assertIn('10am', html)
        self.assertNotIn('**', html)
        self.assertNotIn('- open', html)
        self.assertIn('open', html)

    def test_commitments_component_no_markdown(self):
        html = co.commitments(COMMIT)
        self.assertIn('Ship the deck', html)
        self.assertNotIn('**', html)

    def test_chat_sections_not_raw_paragraph_dump(self):
        proc, html = run_chat(chat_board())
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertNotIn('<p>Weekly sync', html)
        self.assertNotIn('**', html)
        self.assertNotIn('- open', html)


if __name__ == '__main__':
    unittest.main()
