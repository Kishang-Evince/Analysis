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


import ignore_filter as f  # noqa: E402
import resolve as r  # noqa: E402


class WorkingFilesLiveOutsideOutput(unittest.TestCase):
    def test_the_working_files_are_in_the_work_folder(self):
        self.assertEqual(f.RUN_STARTED, WORK + '/run_started')
        self.assertEqual(r.BOARD, '/home/user/memory/board.json')

    def test_only_the_board_page_stays_in_the_output_folder(self):
        self.assertLessEqual(skill_paths('SKILL.md'), {'/home/user/output/action-board.html'})

    def test_the_board_is_kept_where_later_chat_turns_can_read_it(self):
        # /home/user/work is wiped between chat turns, /home/user/memory is not
        with open(os.path.join(SKILL, 'SKILL.md'), encoding='utf-8') as fh:
            text = fh.read()
        self.assertIn('/home/user/memory/board.json', text)
        self.assertNotIn('/home/user/work/board.json', text)


if __name__ == '__main__':
    unittest.main()
