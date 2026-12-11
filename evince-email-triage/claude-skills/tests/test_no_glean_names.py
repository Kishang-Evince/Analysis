import glob
import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BAD = ('/home/user', 'Update email message', 'Get email message', 'Get calendar view', 'List messages', 'Open File In Canvas', 'Glean')


class NoGleanNames(unittest.TestCase):
    def test_skill_files_name_no_glean_tool_or_path(self):
        files = glob.glob(os.path.join(ROOT, '*', 'SKILL.md'))
        self.assertGreaterEqual(len(files), 4)
        for p in files:
            text = open(p, encoding='utf-8').read()
            for bad in BAD:
                self.assertNotIn(bad, text, f'{p} still names {bad}')


if __name__ == '__main__':
    unittest.main()
