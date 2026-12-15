import copy
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'scripts'))
sys.path.insert(0, HERE)

import apply_ignored as ai  # noqa: E402
from test_phases_design import board  # noqa: E402


class ApplyIgnored(unittest.TestCase):
    def test_cards_whose_cid_is_ignored_leave_the_board(self):
        out = ai.apply(board(), [{'cid': 'c2', 'subject': 'PO 4471', 'ignoredAt': 't'}])
        self.assertEqual([c['cid'] for c in out['must']], ['c1'])
        self.assertEqual(len(out['waiting']), 1)

    def test_ignored_rows_are_numbered_in_entry_order_with_their_cards(self):
        out = ai.apply(board(), [{'cid': 'w1', 'subject': 'Feedback'}, {'cid': 'c2', 'subject': 'PO 4471'}])
        self.assertEqual([(r['n'], r['subject']) for r in out['ignored']], [(1, 'Feedback'), (2, 'PO 4471')])
        self.assertEqual(out['ignored'][1]['cards'][0]['section'], 'must')

    def test_entry_whose_card_is_not_on_this_board_still_shows_with_no_cards(self):
        out = ai.apply(board(), [{'cid': 'gone', 'subject': 'Old thread'}])
        self.assertEqual(out['ignored'][0]['subject'], 'Old thread')
        self.assertEqual(out['ignored'][0]['cards'], [])

    def test_no_entries_leaves_the_board_as_it_was(self):
        b = board()
        out = ai.apply(b, [])
        self.assertEqual(out['must'], b['must'])
        self.assertEqual(out['ignored'], [])

    def test_input_board_is_not_changed(self):
        b = board()
        before = copy.deepcopy(b)
        ai.apply(b, [{'cid': 'c1', 'subject': 'Audit evidence'}])
        self.assertEqual(b, before)


if __name__ == '__main__':
    unittest.main()
