import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
RENDER = os.path.join(os.path.dirname(HERE), 'scripts', 'render.py')
BOARD = '{"must":[{"person":"A B","subject":"S","ask":"Send it.","cid":"x"}],"summary":"x"}'


class ViewOnly(unittest.TestCase):
    def test_flag_hides_write_controls(self):
        with tempfile.TemporaryDirectory() as d:
            b, o = os.path.join(d, 'b.json'), os.path.join(d, 'o.html')
            open(b, 'w').write(BOARD)
            subprocess.run([sys.executable, RENDER, b, o, '--mode', 'chat', '--view-only'], check=True, capture_output=True)
            html = open(o, encoding='utf-8').read()
            self.assertIn('View only.', html)
            self.assertIn('.toolbar', html)


if __name__ == '__main__':
    unittest.main()
