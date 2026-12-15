import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
RENDER = os.path.join(HERE, '..', 'scripts', 'render.py')

from test_phases_design import board  # noqa: E402


class NextRun(unittest.TestCase):
    def test_static_render_hides_a_card_ignored_in_the_data_file(self):
        with tempfile.TemporaryDirectory() as d:
            src = os.path.join(d, 'board.json')
            out = os.path.join(d, 'out.html')
            data = os.path.join(d, 'data.json')
            with open(src, 'w', encoding='utf-8') as f:
                json.dump(board(), f)
            with open(data, 'w', encoding='utf-8') as f:
                json.dump({'ignored': [{'cid': 'c1', 'subject': 'Audit evidence'}], 'drafts': []}, f)
            r = subprocess.run([sys.executable, RENDER, src, out, '--mode', 'chat', '--view-only', '--design', 'phases'],
                               capture_output=True, text=True, env=dict(os.environ, BOARD_DATA=data))
            self.assertEqual(r.returncode, 0, r.stderr)
            with open(out, encoding='utf-8') as f:
                page = f.read()
            self.assertNotIn('Send the audit pack.', page)
            self.assertIn('Ignored (1)', page)


if __name__ == '__main__':
    unittest.main()
