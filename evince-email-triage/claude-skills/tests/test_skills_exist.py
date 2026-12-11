import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAMED = ('board-layout', 'meeting-prep', 'triage-board', 'brief-ui', 'ignore-actions')


class SkillsExist(unittest.TestCase):
    def test_every_named_skill_has_name_and_description(self):
        for n in NAMED:
            text = open(os.path.join(ROOT, n, 'SKILL.md'), encoding='utf-8').read()
            head = text.split('---')[1]
            self.assertRegex(head, r'(?m)^name: ' + re.escape(n) + r'$')
            self.assertRegex(head, r'(?m)^description: \S')


if __name__ == '__main__':
    unittest.main()
