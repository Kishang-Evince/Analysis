import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, '..', 'scripts')
sys.path.insert(0, SCRIPTS)
import components as co  # noqa: E402


def card(**over):
    base = dict(person='Carol Reyes', subject='Q3 numbers', ask='Confirm.', action='Reply.', confidence='High',
                ownership='Direct', messages='1', why='Direct ask.', due='Oct 16, 2026 (Fri), passed',
                original='Oct 15', latest='Oct 16')
    base.update(over)
    return base


class Components(unittest.TestCase):
    def test_inbound_card_has_person_subject_ask(self):
        html = co.inbound_card(card(), 1, 'Oct 23, 2026')
        self.assertIn('Carol Reyes', html)
        self.assertIn('Q3 numbers', html)
        self.assertIn('Confirm.', html)

    def test_commitments_use_commit_list_fragment(self):
        html = co.commitments({'mine': [dict(who='Dan Lee', what='Ship the deck', due='Oct 24', status='In progress')],
                               'others': []})
        self.assertIn('Mine', html)
        self.assertIn('Ship the deck', html)
        self.assertNotIn('<p>Ship the deck</p>', html)

    def test_meetings_use_meeting_card_fragment(self):
        cards = co.meetings({'entries': ['Weekly sync, 10am\n- open point one'], 'unsummarized': []})
        html = ''.join(cards)
        self.assertIn('Weekly sync', html)
        self.assertIn('10am', html)
        self.assertNotIn('<p>', html)

    def test_live_link_has_url(self):
        self.assertIn('app.glean.com/chat/agents/9953', co.live_link())

    def test_no_kpi_class_anywhere(self):
        blob = (co.inbound_card(card(), 1, 'Oct 23, 2026')
                + co.commitments({'mine': [dict(who='Dan', what='x', due='d', status='s')], 'others': []})
                + ''.join(co.meetings({'entries': ['Sync, 9am'], 'unsummarized': []}))
                + co.live_link())
        self.assertNotIn('kpi', blob)


if __name__ == '__main__':
    unittest.main()
