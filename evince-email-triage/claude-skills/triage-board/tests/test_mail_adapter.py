import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'scripts'))

import mail_adapter as ma  # noqa: E402
import triage as t  # noqa: E402


def inbox(mid, subject, sender, when='2026-12-09T14:37:18.000Z', summary='hello', read=False, name=None):
    return {'id': mid, 'uri': 'mail:///messages/' + mid, 'subject': subject, 'sender': sender, 'senderName': name or sender,
            'recipients': None, 'namedRecipients': None, 'receivedDateTime': when, 'sentDateTime': when, 'summary': summary,
            'isRead': read, 'webLink': 'https://outlook.example/' + mid, 'importance': 'normal', 'hasAttachments': False}


def sent(mid, subject, to, when='2026-12-08T12:00:00.000Z', summary='sent text', owner='me@corp.com'):
    return {'id': mid, 'subject': subject, 'sender': owner, 'senderName': 'Me', 'recipients': list(to),
            'namedRecipients': [{'name': a.split('@')[0].title(), 'address': a} for a in to],
            'receivedDateTime': when, 'sentDateTime': when, 'summary': summary, 'isRead': True, 'webLink': 'https://outlook.example/' + mid}


class AdaptTests(unittest.TestCase):
    def cid(self, out, mid):
        return next(m['conversationId'] for m in out if m['id'] == mid)

    def test_re_prefix_same_person_one_conversation(self):
        out = ma.adapt([inbox('a', 'Budget', 'x@a.com'), inbox('b', 'RE: Budget', 'x@a.com')], [])
        self.assertEqual(self.cid(out, 'a'), self.cid(out, 'b'))

    def test_different_subjects_different_conversations(self):
        out = ma.adapt([inbox('a', 'Budget', 'x@a.com'), inbox('b', 'Roadmap', 'x@a.com')], [])
        self.assertNotEqual(self.cid(out, 'a'), self.cid(out, 'b'))

    def test_same_subject_unrelated_senders_not_merged(self):
        out = ma.adapt([inbox('a', 'Weekly update', 'x@a.com'), inbox('b', 'Weekly update', 'y@b.com')], [])
        self.assertNotEqual(self.cid(out, 'a'), self.cid(out, 'b'))

    def test_sent_reply_joins_inbox_thread(self):
        out = ma.adapt([inbox('a', 'Budget', 'x@a.com')], [sent('s', 'Re: Budget', ['x@a.com', 'z@c.com'])])
        self.assertEqual(self.cid(out, 'a'), self.cid(out, 's'))

    def test_sent_to_other_person_same_subject_stays_apart(self):
        out = ma.adapt([inbox('a', 'Budget', 'x@a.com')], [sent('s', 'Budget', ['q@q.com'])])
        self.assertNotEqual(self.cid(out, 'a'), self.cid(out, 's'))

    def test_inbox_shape(self):
        m = ma.adapt([inbox('a', 'Budget', 'x@a.com', name='Xavier', summary='please review', read=True)], [])[0]
        self.assertEqual(m['from'], {'emailAddress': {'address': 'x@a.com', 'name': 'Xavier'}})
        self.assertEqual((m['receivedDateTime'], m['isRead'], m['bodyPreview'], m['webLink']),
                         ('2026-12-09T14:37:18.000Z', True, 'please review', 'https://outlook.example/a'))
        self.assertNotIn('sentDateTime', m)

    def test_sent_shape_has_no_received_time(self):
        m = ma.adapt([], [sent('s', 'Budget', ['x@a.com'])])[0]
        self.assertNotIn('receivedDateTime', m)
        self.assertEqual(m['sentDateTime'], '2026-12-08T12:00:00.000Z')
        self.assertEqual(t.address(m['toRecipients'][0]), 'x@a.com')
        self.assertEqual(m['toRecipients'][0]['emailAddress']['name'], 'X')

    def test_null_summary_becomes_empty_preview(self):
        self.assertEqual(ma.adapt([inbox('a', 'Hi', 'x@a.com', summary=None)], [])[0]['bodyPreview'], '')

    def test_calendar_replies_dropped(self):
        out = ma.adapt([], [sent('s1', 'Accepted: Sync ', ['x@a.com']), sent('s2', 'Declined: Sync', ['x@a.com']),
                            sent('s3', 'Tentative: Sync', ['x@a.com']), sent('s4', 'Sync notes', ['x@a.com'])])
        self.assertEqual([m['id'] for m in out], ['s4'])

    def test_paging_footer_and_junk_ignored(self):
        footer = {'moreResults': True, 'nextOffset': 3}
        out = ma.adapt([inbox('a', 'Hi', 'x@a.com'), footer, None, 'text'], [footer])
        self.assertEqual([m['id'] for m in out], ['a'])

    def test_empty_input(self):
        self.assertEqual(ma.adapt([], []), [])

    def test_same_message_twice_kept_once(self):
        out = ma.adapt([inbox('a', 'Hi', 'x@a.com'), inbox('a', 'Hi', 'x@a.com')], [])
        self.assertEqual(len(out), 1)

    def test_output_loads_in_triage(self):
        out = ma.adapt([inbox('a', 'Budget', 'x@a.com')], [sent('s', 'Re: Budget', ['x@a.com'])])
        found = []
        t.find_messages(out, found)
        self.assertEqual(len(found), 2)


if __name__ == '__main__':
    unittest.main()
