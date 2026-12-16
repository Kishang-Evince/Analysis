import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.join(HERE, '..')
sys.path.insert(0, os.path.join(SKILL, 'scripts'))
WORK = '/home/user/work'


def skill_paths(*names):
    found = set()
    for name in names:
        with open(os.path.join(SKILL, name), encoding='utf-8') as fh:
            found |= set(re.findall(r'/home/user/output/[A-Za-z_.-]+', fh.read()))
    return found


import board_gate as g  # noqa: E402
import triage as t  # noqa: E402


class WorkingFilesLiveOutsideOutput(unittest.TestCase):
    def test_the_working_files_are_in_the_work_folder(self):
        self.assertEqual(t.BODIES, WORK + '/bodies.json')
        self.assertEqual(t.RUN_STARTED, WORK + '/run_started')
        self.assertEqual(g.BOARD, WORK + '/board.json')
        self.assertEqual(g.CLASSIFIED, WORK + '/classified.json')

    def test_the_gate_keeps_its_tries_beside_the_board(self):
        self.assertEqual(g.tries_path(), WORK + '/gate_tries.json')

    def test_the_skill_text_sends_nothing_to_the_output_folder(self):
        self.assertEqual(skill_paths('SKILL.md'), set())


if __name__ == '__main__':
    unittest.main()
