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
        self.assertEqual(g.BOARD, '/home/user/memory/board.json')
        self.assertEqual(g.CLASSIFIED, WORK + '/classified.json')

    def test_the_gate_keeps_its_tries_in_the_work_folder(self):
        self.assertEqual(g.tries_path(), WORK + '/gate_tries.json')

    def test_the_skill_text_sends_nothing_to_the_output_folder(self):
        self.assertEqual(skill_paths('SKILL.md'), set())

    def test_the_board_is_kept_where_later_chat_turns_can_read_it(self):
        # /home/user/work is wiped between chat turns, /home/user/memory is not
        with open(os.path.join(SKILL, 'SKILL.md'), encoding='utf-8') as fh:
            text = fh.read()
        self.assertIn('/home/user/memory/board.json', text)
        self.assertNotIn('/home/user/work/board.json', text)


if __name__ == '__main__':
    unittest.main()
