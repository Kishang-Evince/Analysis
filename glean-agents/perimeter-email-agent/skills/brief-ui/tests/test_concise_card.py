import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, '..', 'scripts')
sys.path.insert(0, SCRIPTS)
import components as co  # noqa: E402


def card(**over):
    base = dict(person='Carol Reyes', subject='Q3 numbers', ask='Confirm.', action='Reply.', confidence='High',
                ownership='Direct', messages='1', why='Direct ask.', due='Oct 16, 2026, passed')
    base.update(over)
    return base


class ConciseCard(unittest.TestCase):
    def test_four_fields_fold_into_one_meta_line(self):
        html = co.inbound_card(card(original='O1', latest='L1', more='M1', also='A1'), 1, 'Oct 23, 2026')
        for v in ('O1', 'L1', 'M1', 'A1'):
            self.assertIn(v, html)
        # the four separate key-value rows are gone
        self.assertNotIn('Original ask', html)
        self.assertNotIn('Latest update', html)
        self.assertNotIn('More asks', html)
        self.assertNotIn('Also waiting on', html)

    def test_only_latest_renders_just_that(self):
        html = co.inbound_card(card(latest='L9'), 1, 'Oct 23, 2026')
        self.assertIn('L9', html)
        self.assertNotIn('Original:', html)
        self.assertNotIn('More:', html)


if __name__ == '__main__':
    unittest.main()
