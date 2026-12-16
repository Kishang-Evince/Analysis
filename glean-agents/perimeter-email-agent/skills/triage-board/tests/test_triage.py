import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, '..', 'scripts')
sys.path.insert(0, SCRIPTS)
import triage as t  # noqa: E402


def addr(a):
    return {'emailAddress': {'address': a}}


def inbound(cid, when, subject='S', sender='a@x.com', read=False, cats=None, importance='normal', flagged=False, to=None):
    return {'id': f'{cid}-in-{when}', 'conversationId': cid, 'receivedDateTime': when, 'subject': subject,
            'from': addr(sender), 'toRecipients': [addr(a) for a in (to or ['me@x.com'])], 'isRead': read,
            'categories': cats or [], 'importance': importance,
            'flag': {'flagStatus': 'flagged' if flagged else 'notFlagged'}}


def sent(cid, when, to=('b@x.com',), subject='S', cc=()):
    return {'id': f'{cid}-out-{when}', 'conversationId': cid, 'sentDateTime': when, 'subject': subject,
            'toRecipients': [addr(a) for a in to], 'ccRecipients': [addr(a) for a in cc], 'categories': []}


def sent_with_received_time(cid, when, sender='me@x.com', to=('b@x.com',), subject='S'):
    """A sent message as the run really returns it: the select list asks for both times, so a sent message carries receivedDateTime too."""
    m = sent(cid, when, to=to, subject=subject)
    m['receivedDateTime'] = when
    m['from'] = addr(sender)
    return m


def mail_file(directory, name, messages, mtime=None):
    path = os.path.join(directory, name)
    with open(path, 'w', encoding='utf-8') as fh:
        json.dump([{'content': [{'type': 'text', 'text': {'successfull': True, 'data': {'value': messages}}}]}], fh)
    if mtime is not None:
        os.utime(path, (mtime, mtime))
    return path


class PromiseTests(unittest.TestCase):
    def test_promise_sentences_find_one_per_promise_and_skip_negated_conditional_and_quoted(self):
        self.assertEqual(t.promise_sentences("I'll send the forecast by Friday. I will approve the terms by Monday."),
                         ["I'll send the forecast by Friday.", 'I will approve the terms by Monday.'])
        self.assertEqual(t.promise_sentences("I'm making sure that deadline will be provided by tomorrow by EOD."),
                         ["I'm making sure that deadline will be provided by tomorrow by EOD."])
        self.assertEqual(t.promise_sentences("Hi Bob,\nI'll get back to you soon on the budget.\nKishan"), ["I'll get back to you soon on the budget."])
        self.assertEqual(t.promise_sentences("Sorry, I can't cover Thursday after all."), [])
        self.assertEqual(t.promise_sentences('I will review it if the budget clears.'), [])
        self.assertEqual(t.promise_sentences("Thanks.\n> On Monday Kishan wrote:\n> I'll send it Friday."), [])
        self.assertEqual(t.promise_sentences("Thanks.\nOn Mon, Dec 1, 2026 Kishan wrote:\nI'll send it Friday."), [])
        self.assertEqual(t.promise_sentences('Can you send the quote by Thursday?'), [])
        self.assertEqual(t.promise_sentences(''), [])

    def test_outlook_style_quoted_text_and_non_promises_are_not_counted(self):
        self.assertEqual(t.promise_sentences("Thanks!\r\n\r\nFrom: Bob <b@x.com>\r\nSent: Monday\r\nI'll send the numbers Friday."), [])
        self.assertEqual(t.promise_sentences("Thanks! On Mon, Dec 1, 2026 Bob wrote: I'll send the numbers Friday."), [])
        self.assertEqual(t.promise_sentences("Noted.\n________________________________\nI will approve it Monday."), [])
        self.assertEqual(t.promise_sentences("I'll be out of office until Monday."), [])
        self.assertEqual(t.promise_sentences("We'll never ask for your password."), [])
        self.assertEqual(t.promise_sentences('The report will be sent automatically.'), [])
        self.assertEqual(t.promise_sentences("I'll send the deck Friday."), ["I'll send the deck Friday."])

    def test_triage_marks_promises_cut_previews_and_my_name(self):
        me = {'emailAddress': {'address': 'me@x.com', 'name': 'Kishan Gajipara'}}
        long_in = inbound('A', '2026-11-04T09:00:00Z', subject='Q1 hiring plan')
        long_in['bodyPreview'] = 'Hi Kishan, ' + 'x' * 245
        long_in['toRecipients'] = [me]
        short_in = inbound('B', '2026-11-04T08:00:00Z', subject='Ping')
        short_in['bodyPreview'] = 'Hi Kishan, quick note on the lease.'
        short_in['toRecipients'] = [me]
        promise_in = inbound('C', '2026-11-04T07:00:00Z', subject='Contract status', to=['me@x.com'])
        promise_in['bodyPreview'] = "Hi Kishan,\nWe'll respond next week. I will approve the final terms by Monday."
        out_msg = sent('D', '2026-11-04T10:00:00Z', to=('bob@x.com',), subject='Budget question')
        out_msg['bodyPreview'] = "Hi Bob,\nI'll get back to you soon on the budget.\nKishan"
        out = t.triage([long_in, short_in, promise_in, out_msg])
        rows = {r['cid']: r for r in out['conversations']}
        self.assertEqual((rows['A']['previewCut'], rows['B']['previewCut']), (True, False))
        self.assertEqual(rows['C']['promises'], ["We'll respond next week.", 'I will approve the final terms by Monday.'])
        self.assertEqual(out['awaiting'][0]['promises'], ["I'll get back to you soon on the budget."])
        self.assertEqual(out['me_name'], 'Kishan Gajipara')

    def test_the_table_shows_promise_counts_and_the_preview_state(self):
        msg = inbound('A', '2026-11-04T09:00:00Z', subject='Contract status')
        msg['bodyPreview'] = 'I will approve the terms by Monday.'
        out_msg = sent('D', '2026-11-04T10:00:00Z', subject='Budget question')
        out_msg['bodyPreview'] = "I'll get back to you soon."
        text = '\n'.join(t.render(t.triage([msg, out_msg]), 1))
        self.assertIn('promises 1|cid A', text)
        self.assertIn('|full|', text)
        self.assertIn('promises 1|cid D', text)


class SentAskTests(unittest.TestCase):
    def test_sent_lines_mark_whether_the_newest_message_asks_for_something(self):
        def row(preview):
            m = sent('S', '2026-11-04T10:00:00Z', subject='X')
            m['bodyPreview'] = preview
            return t.triage([m])['awaiting'][0]['asks']
        self.assertTrue(row('Hi,\nCan you send the vendor quote by Thursday?\nThanks,\nKishan'))
        self.assertTrue(row('Please both confirm the offsite agenda by Wednesday.'))
        self.assertTrue(row('Could you share the numbers?'))
        self.assertFalse(row("Hi Bob,\nI'll get back to you soon on the budget.\nKishan"))
        self.assertFalse(row('Here is the leadership deck as promised.'))
        self.assertFalse(row('Thanks!\nFrom: Bob\nSent: Monday\nCan you send it?'))

    def test_the_table_shows_ask_or_noask_on_sent_lines(self):
        m = sent('S', '2026-11-04T10:00:00Z', subject='Vendor quote')
        m['bodyPreview'] = 'Can you send the quote?'
        self.assertIn('|ask|promises 0|cid S', '\n'.join(t.render(t.triage([m]), 1)))


class InboundAskTests(unittest.TestCase):
    def rows(self, preview, to=('me@x.com',), cc=()):
        m = inbound('A', '2026-11-04T09:00:00Z', subject='Roadmap input', to=list(to))
        m['ccRecipients'] = [addr(a) for a in cc]
        m['bodyPreview'] = preview
        filler = [inbound(f'F{i}', f'2026-11-03T0{i}:00:00Z', to=['me@x.com']) for i in range(3)]
        return {r['cid']: r for r in t.triage([m] + filler)['conversations']}['A']

    def test_inbound_lines_mark_a_direct_ask_to_the_user(self):
        r = self.rows('Kishan, the offsite is on Friday, but I need your roadmap input by Wednesday.\nAlice')
        self.assertEqual((r['asks'], r['direct']), (True, True))
        self.assertTrue(self.rows('Kishan, can you send the revised proposal by Friday?\nDana')['asks'])
        self.assertTrue(self.rows('We need you to sign the form today.')['asks'])
        self.assertFalse(self.rows('FYI: partner meeting went well.')['asks'])

    def test_a_cc_only_mail_is_not_direct(self):
        r = self.rows('Can you send it?', to=('bob@x.com',), cc=('me@x.com',))
        self.assertFalse(r['direct'])

    def test_the_table_shows_ask_on_inbound_lines(self):
        m = inbound('A', '2026-11-04T09:00:00Z', subject='Revised proposal')
        m['bodyPreview'] = 'Can you send the revised proposal?'
        self.assertIn('|ask|nodate|promises 0|cid A', '\n'.join(t.render(t.triage([m]), 1)))


class TriageTests(unittest.TestCase):
    def test_one_row_per_conversation(self):
        out = t.triage([inbound('A', '2026-11-04T09:00:00Z'), inbound('A', '2026-11-04T10:00:00Z'), inbound('B', '2026-11-04T08:00:00Z')])
        rows = {r['cid']: r for r in out['conversations']}
        self.assertEqual(sorted(rows), ['A', 'B'])
        self.assertEqual(rows['A']['count'], 2)

    def test_reply_in_conversation_not_split(self):
        out = t.triage([inbound('A', '2026-11-04T09:00:00Z', subject='Vendor onboarding checklist'),
                        inbound('A', '2026-11-04T10:00:00Z', subject='Re: Vendor onboarding checklist')])
        self.assertEqual(len(out['conversations']), 1)
        self.assertEqual(out['conversations'][0]['subject'], 'Re: Vendor onboarding checklist')

    def test_same_subject_other_cid_is_flagged_not_merged(self):
        out = t.triage([inbound('A', '2026-11-04T09:00:00Z', subject='Launch plan v1'),
                        inbound('B', '2026-11-04T10:00:00Z', subject='Re: Launch plan v1')])
        rows = {r['cid']: r for r in out['conversations']}
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows['A']['sameSubjectAs'], ['B'])
        self.assertEqual(rows['B']['sameSubjectAs'], ['A'])

    def test_sent_after_flag(self):
        out = t.triage([inbound('A', '2026-11-04T09:00:00Z'), sent('A', '2026-11-04T10:00:00Z'), inbound('B', '2026-11-04T09:00:00Z')])
        rows = {r['cid']: r for r in out['conversations']}
        self.assertTrue(rows['A']['sentAfter'])
        self.assertFalse(rows['B']['sentAfter'])

    def test_awaiting_lists_every_sent_conversation_with_replies_after(self):
        out = t.triage([sent('W1', '2026-11-04T10:00:00Z', to=('b@x.com', 'c@x.com')),
                        sent('W2', '2026-11-04T10:00:00Z'),
                        inbound('W2', '2026-11-04T11:00:00Z', sender='d@x.com')])
        rows = {r['cid']: r for r in out['awaiting']}
        self.assertEqual(rows['W1']['to'], ['b@x.com', 'c@x.com'])
        self.assertEqual(rows['W1']['repliesAfter'], [])
        self.assertEqual(rows['W2']['repliesAfter'], [{'from': 'd@x.com', 'received': '2026-11-04T11:00:00Z', 'ack': False, 'auto': False}])

    def test_reports_facts_only_automatic_reply_stays_listed(self):
        out = t.triage([sent('W1', '2026-11-04T10:00:00Z'),
                        inbound('W1', '2026-11-04T10:05:00Z', subject='Automatic reply: S', sender='b@x.com')])
        self.assertEqual([r['cid'] for r in out['awaiting']], ['W1'])
        self.assertEqual(out['awaiting'][0]['repliesAfter'][0]['from'], 'b@x.com')

    def test_sent_found_by_owner_when_received_time_is_present(self):
        out = t.triage([inbound('A', '2026-11-04T09:00:00Z', sender='a@x.com'), inbound('B', '2026-11-04T09:30:00Z', sender='c@x.com'),
                        sent_with_received_time('W1', '2026-11-04T10:00:00Z')])
        self.assertEqual([r['cid'] for r in out['awaiting']], ['W1'])
        self.assertEqual(sorted(r['cid'] for r in out['conversations']), ['A', 'B'])

    def test_sent_after_with_received_time_present(self):
        out = t.triage([inbound('A', '2026-11-04T09:00:00Z', sender='a@x.com'), inbound('B', '2026-11-04T09:30:00Z', sender='c@x.com'),
                        sent_with_received_time('A', '2026-11-04T10:00:00Z', to=('a@x.com',))])
        rows = {r['cid']: r for r in out['conversations']}
        self.assertTrue(rows['A']['sentAfter'])
        self.assertEqual([r['cid'] for r in out['awaiting']], ['A'])

    def test_own_brief_mail_is_left_out(self):
        own = inbound('D1', '2026-11-04T07:00:00Z', subject='Daily brief: Nov 4', sender='me@x.com', to=['me@x.com'])
        other = inbound('D2', '2026-11-04T07:00:00Z', subject='Daily brief: Nov 4', sender='news@x.com', to=['me@x.com'])
        out = t.triage([own, other])
        self.assertEqual([r['cid'] for r in out['conversations']], ['D2'])

    def test_own_brief_mail_is_left_out_whatever_follows_the_words(self):
        subs = ['Daily brief, Dec 16, 2026', 'Daily brief - Dec 16', 'daily brief', 'Weekly brief, Dec 14']
        own = [inbound('B%d' % i, '2026-11-04T07:00:00Z', subject=x, sender='me@x.com', to=['me@x.com']) for i, x in enumerate(subs)]
        other = inbound('K', '2026-11-04T07:00:00Z', subject='Daily briefing from the vendor', sender='news@x.com', to=['me@x.com'])
        out = t.triage(own + [other])
        self.assertEqual([r['cid'] for r in out['conversations']], ['K'])
        self.assertIsNone(t.BRIEF_SUBJECT.match('Daily briefing notes'))  # only the two words count, not a longer word

    def test_row_facts(self):
        out = t.triage([inbound('A', '2026-11-04T10:00:00Z', read=True, cats=['Blue'], importance='high', flagged=True, sender='Boss@X.com')])
        row = out['conversations'][0]
        self.assertEqual((row['unread'], row['flag'], row['importance'], row['categories'], row['from']),
                         (False, True, 'high', ['Blue'], 'boss@x.com'))

    def test_rows_are_newest_first(self):
        out = t.triage([inbound('A', '2026-11-04T08:00:00Z'), inbound('B', '2026-11-04T11:00:00Z'), inbound('C', '2026-11-04T09:00:00Z')])
        self.assertEqual([r['cid'] for r in out['conversations']], ['B', 'C', 'A'])


class LoadTests(unittest.TestCase):
    def test_newer_file_overrides_a_stale_one_and_bad_files_are_skipped(self):
        with tempfile.TemporaryDirectory() as d:
            old = dict(inbound('C1', '2026-11-04T10:00:00Z'), id='m1', isRead=False)
            new = dict(old, isRead=True)
            mail_file(d, 'OUTLOOK_LIST_MESSAGES_a.json', [old], mtime=1000)
            mail_file(d, 'OUTLOOK_LIST_MESSAGES_b.json', [new], mtime=2000)
            with open(os.path.join(d, 'OUTLOOK_LIST_MESSAGES_bad.json'), 'w') as fh:
                fh.write('{nope')
            mail = t.load_mail(os.path.join(d, 'OUTLOOK_LIST_MESSAGES_*.json'))
            self.assertEqual(len(mail), 1)
            self.assertTrue(mail[0]['isRead'])


class AgeTests(unittest.TestCase):
    TODAY = '2026-11-19'

    def rows(self, **kw):
        mail = [inbound('A', '2026-11-06T05:55:22Z', read=True, subject='Old read'),
                inbound('B', '2026-11-06T05:55:22Z', read=False, subject='Old unread'),
                inbound('C', '2026-11-18T05:55:22Z', read=True, subject='New read')]
        return {r['subject']: r for r in t.triage(mail, **kw)['conversations']}

    def test_read_mail_older_than_read_days_is_old(self):
        r = self.rows(today=self.TODAY)
        self.assertEqual((r['Old read']['ageDays'], r['Old read']['old']), (13, True))

    def test_unread_mail_is_never_old(self):
        self.assertFalse(self.rows(today=self.TODAY)['Old unread']['old'])

    def test_read_mail_inside_read_days_is_not_old(self):
        self.assertFalse(self.rows(today=self.TODAY)['New read']['old'])

    def test_default_window_is_seven_days(self):
        # DAYS is one value: the read cutoff default is 7, so read mail 5 days old still counts, 8 days old is handled.
        mail = [inbound('A', '2026-11-14T05:55:22Z', read=True, subject='Five'), inbound('B', '2026-11-11T05:55:22Z', read=True, subject='Eight')]
        rows = {r['subject']: r for r in t.triage(mail, today=self.TODAY)['conversations']}
        self.assertFalse(rows['Five']['old'])
        self.assertTrue(rows['Eight']['old'])

    def test_read_days_changes_the_verdict(self):
        self.assertFalse(self.rows(today=self.TODAY, read_days=14)['Old read']['old'])
        self.assertTrue(self.rows(today=self.TODAY, read_days=0)['New read']['old'])

    def test_table_line_shows_age_and_old(self):
        lines = t.render(t.triage([inbound('A', '2026-11-06T05:55:22Z', read=True)], today=self.TODAY), 1)
        self.assertIn('|age 13d|old|', lines[1])
        lines = t.render(t.triage([inbound('A', '2026-11-18T05:55:22Z', read=True)], today=self.TODAY), 1)
        self.assertIn('|age 1d|new|', lines[1])

    def test_cli_takes_today_and_read_days(self):
        with tempfile.TemporaryDirectory() as d:
            mail_file(d, 'OUTLOOK_LIST_MESSAGES_a.json', [inbound('A', '2026-11-06T05:55:22Z', read=True)])
            env = dict(os.environ, TRIAGE_MAIL_GLOB=os.path.join(d, 'OUTLOOK_LIST_MESSAGES_*.json'))
            script = os.path.join(SCRIPTS, 'triage.py')
            out = subprocess.run([sys.executable, '-I', script, '--today', '2026-11-19', '--read-days', '14'], capture_output=True, text=True, env=env).stdout
            self.assertIn('|age 13d|new|', out)
            out = subprocess.run([sys.executable, '-I', script, '--today', '2026-11-06'], capture_output=True, text=True, env=env).stdout
            self.assertIn('|age 0d|new|', out)


class CliTests(unittest.TestCase):
    def run_cli(self, glob_pattern):
        env = dict(os.environ, TRIAGE_MAIL_GLOB=glob_pattern)
        return subprocess.run([sys.executable, '-I', os.path.join(SCRIPTS, 'triage.py')], capture_output=True, text=True, env=env)

    def test_prints_header_then_one_line_per_row(self):
        with tempfile.TemporaryDirectory() as d:
            mail_file(d, 'OUTLOOK_LIST_MESSAGES_a.json', [inbound('C1', '2026-11-04T10:00:00Z', subject='Audit evidence'),
                                                         sent('W1', '2026-11-04T09:00:00Z', subject='Headcount')])
            proc = self.run_cli(os.path.join(d, 'OUTLOOK_LIST_MESSAGES_*.json'))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        lines = proc.stdout.strip().splitlines()
        self.assertEqual(lines[0], 'files 1 conversations 1 awaiting 1')
        self.assertTrue(lines[1].startswith('I1|2026-11-04T10:00:00Z|unread|'))
        self.assertIn('Audit evidence', lines[1])
        self.assertTrue(lines[1].endswith('cid C1'))
        self.assertTrue(lines[2].startswith('W1|2026-11-04T09:00:00Z|to b@x.com|'))

    def test_empty_folder_prints_files_0_exit_0(self):
        with tempfile.TemporaryDirectory() as d:
            proc = self.run_cli(os.path.join(d, 'OUTLOOK_LIST_MESSAGES_*.json'))
        self.assertEqual(proc.returncode, 0)
        self.assertEqual(proc.stdout.strip(), 'files 0')


class AskWordingTests(unittest.TestCase):
    """One sentence per kind of ask from the email guides, and the wording that must not count as an ask."""

    ASKS = [
        'You will need to sign off on the vendor contract before it goes to legal.',
        'Need your eyes on this before it goes out.',
        'Join the 3pm sync, we need you there.',
        'One thing I do need from you: the Q1 hiring plan.',
        'Your approval is needed before Thursday.',
        'Still awaiting your sign-off on the plan.',
        'Would you mind sharing the deck with the team.',
        'Do you think you might be able to help me out with these reports.',
        'Any chance you can cover my shift next Tuesday.',
        'I was wondering if you could look at the numbers.',
        'I was hoping you could work this Saturday.',
        'It would be nice if the dashboard numbers got refreshed.',
        'I would really appreciate a quick review.',
        'Send me the deck when you can.',
        'Kishan, complete the compliance training by Friday.',
        'Kindly share the minutes.',
        'Looking forward to your thoughts on the draft.',
        'Get back to me when you have a moment.',
        'I need the approval from you by Wednesday.',
        'The figures from your team are due by Friday.',
        'Kannst du das Dokument pruefen.',
        'Pourriez-vous confirmer la date.',
        'The contract needs your countersignature before Friday.',
        "It's on you to present the Q4 results at Monday's all-hands.",
        'Thoughts?',
        '¿Podrías revisar el contrato antes del viernes?',
    ]
    NOT_ASKS = [
        'FYI, v2.4 shipped this morning. No action needed.',
        'Sharing the updated shortlist for visibility. Nothing needed from you.',
        "I'll send you the signed contract by Friday.",
        'Bob merged pull request #77 into main.',
        'We have received your request #123 and will respond within 2 business days.',
        'Kishan, looks like you might be double booked tomorrow afternoon.',
        "Read this week's top stories and tips.",
        'The agenda works for me.',
        "Sorry, I can't cover the rota on Thursday after all. Please ask Bob instead.",
        'Never mind, I found the file.',
        'Please ignore my last mail, it went to the wrong list.',
        'Here is the summary. Let me know if you have any questions.',
        'Can you believe how fast this quarter went? Great work from the whole team.',
    ]

    def test_every_kind_of_ask_counts(self):
        for text in self.ASKS:
            with self.subTest(text=text):
                self.assertTrue(t.asks_something(text))

    def test_decoys_do_not_count(self):
        for text in self.NOT_ASKS:
            with self.subTest(text=text):
                self.assertFalse(t.asks_something(text))

    def test_the_no_action_guard_works_sentence_by_sentence(self):
        self.assertTrue(t.asks_something('Team, Kishan, can you update the runbook before the next release? The rest of you, FYI only.'))


class SubjectAskTests(unittest.TestCase):
    def test_an_ask_only_in_the_subject_counts(self):
        m = inbound('P', '2026-11-04T09:00:00Z', subject='Please approve PO 4471')
        m['bodyPreview'] = 'Hi Kishan, details are in the attached sheet. Bob'
        self.assertTrue(t.triage([m])['conversations'][0]['asks'])

    def test_a_plain_subject_adds_nothing(self):
        m = inbound('S', '2026-11-04T09:00:00Z', subject='Re: Weekly numbers')
        m['bodyPreview'] = 'Numbers attached.'
        self.assertFalse(t.triage([m])['conversations'][0]['asks'])


class PagingTests(unittest.TestCase):
    def files(self, d, pages):
        for i, msgs in enumerate(pages):
            mail_file(d, f'OUTLOOK_LIST_MESSAGES_{i}.json', msgs, mtime=1000 + i)
        return os.path.join(d, 'OUTLOOK_LIST_MESSAGES_*.json')

    def unread(self, n, start=0):
        return [inbound(f'C{start + i}', '2026-11-04T09:00:00Z') for i in range(n)]

    def test_a_full_unread_page_with_no_next_page_is_cut(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(t.unpaged(self.files(d, [self.unread(50)])), [('unread', 50)])

    def test_a_later_unread_page_or_an_empty_page_clears_it(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(t.unpaged(self.files(d, [self.unread(50), self.unread(11, 50)])), [])
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(t.unpaged(self.files(d, [self.unread(50), []])), [])

    def test_a_short_page_is_complete(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(t.unpaged(self.files(d, [self.unread(49)])), [])


class DateWordTests(unittest.TestCase):
    def test_date_wording_is_found(self):
        for text in ['before Friday', 'by EOD', 'due tomorrow', 'Dec 4', 'the 20th', 'join the 3pm sync', 'next week', 'bis Freitag', 'antes del viernes',
                     'within three business days', 'end of month']:
            with self.subTest(text=text):
                self.assertTrue(t.has_date(text))

    def test_no_date_is_found_in_plain_asks(self):
        for text in ['Please approve PO 4471.', 'Details are in the attached sheet.', 'Can you review the draft?', 'We met yesterday about Q1.']:
            with self.subTest(text=text):
                self.assertFalse(t.has_date(text))


class GapFixTests(unittest.TestCase):
    def test_a_hint_ask_counts(self):
        self.assertTrue(t.asks_something('I think the design still needs another pass. The API team is waiting on the mockups.'))
        self.assertTrue(t.asks_something('The launch is blocked on your sign-off.'))

    def test_a_past_mention_is_no_due_date(self):
        self.assertFalse(t.has_date('The migration finished on Sunday with no customer impact.'))
        self.assertFalse(t.has_date('We met last Monday about the budget.'))
        self.assertTrue(t.has_date('Please send it by Friday.'))
        self.assertTrue(t.has_date('The review was moved, it is now due Friday.'))

    def test_an_answer_word_beats_thanks(self):
        self.assertFalse(t.is_ack('Thanks, approved.\nAlice'))
        self.assertFalse(t.is_ack('Thanks, done. Bob'))
        self.assertTrue(t.is_ack('Thanks, noted.\nAlice'))


class AutoReplyTests(unittest.TestCase):
    def test_automatic_replies_in_other_languages_are_automated(self):
        self.assertTrue(t.is_automated('alice@x.com', 'Automatische Antwort: Budget'))
        self.assertTrue(t.is_automated('bob@x.com', 'R\u00e9ponse automatique : Budget question'))
        self.assertTrue(t.is_automated('system@x.com', 'Undeliverable: Delivery confirmation request'))
        self.assertFalse(t.is_automated('alice@x.com', 'Re: Delivery confirmation request'))


class OtherLanguageAskTests(unittest.TestCase):
    def test_asks_in_more_languages_count(self):
        for text in ('Ciao Kishan,\nPuoi inviarmi il rapporto trimestrale entro venerd\u00ec.\nGrazie, Alice',
                     'Ol\u00e1 Kishan,\nPoderia revisar o contrato do fornecedor at\u00e9 quinta-feira.\nObrigado, Bob',
                     'Hoi Kishan,\nKun je de planning voor het project vandaag nog bevestigen.\nGroet, Carol',
                     '\u0928\u092e\u0938\u094d\u0924\u0947 Kishan,\n\u0915\u0943\u092a\u092f\u093e \u0936\u0941\u0915\u094d\u0930\u0935\u093e\u0930 \u0924\u0915 \u092c\u091c\u091f \u0930\u093f\u092a\u094b\u0930\u094d\u091f \u092d\u0947\u091c \u0926\u0940\u091c\u093f\u090f\u0964\nDana',
                     'Kishan\u3055\u3093\n\u91d1\u66dc\u65e5\u307e\u3067\u306b\u898b\u7a4d\u66f8\u3092\u9001\u3063\u3066\u3044\u305f\u3060\u3051\u307e\u3059\u304b\u3002\nAlice',
                     '\u78ba\u8a8d\u3067\u304d\u307e\u3059\u304b\uff1f'):
            self.assertTrue(t.asks_something(text), text)

    def test_a_japanese_sign_off_and_an_italian_fyi_are_not_asks(self):
        self.assertFalse(t.asks_something('\u30ea\u30ea\u30fc\u30b9\u306f\u5b8c\u4e86\u3057\u307e\u3057\u305f\u3002\n\u3088\u308d\u3057\u304f\u304a\u9858\u3044\u3057\u307e\u3059\u3002'))
        self.assertFalse(t.asks_something('Ciao Kishan,\nTi informo che il rilascio \u00e8 andato bene. Nessuna azione richiesta.\nAlice'))


class OtherLanguageDateTests(unittest.TestCase):
    def test_day_words_in_more_languages_make_a_mail_dated(self):
        for text in ('Puoi inviarmi il rapporto entro venerd\u00ec?', 'Poderia revisar o contrato at\u00e9 quinta-feira?',
                     'Kun je de planning vandaag nog bevestigen?', 'Kannst du das bis morgen pr\u00fcfen?', 'Pouvez-vous r\u00e9pondre demain?',
                     '\u0915\u0943\u092a\u092f\u093e \u0936\u0941\u0915\u094d\u0930\u0935\u093e\u0930 \u0924\u0915 \u092d\u0947\u091c \u0926\u0940\u091c\u093f\u090f\u0964',
                     '\u91d1\u66dc\u65e5\u307e\u3067\u306b\u9001\u3063\u3066\u3044\u305f\u3060\u3051\u307e\u3059\u304b\u3002'):
            self.assertTrue(t.has_date(text), text)


class ActionRequestReplyTests(unittest.TestCase):
    ASK = 'Hi all, can each of you send me your Q1 vendor costs by Monday? Thanks, Kishan'

    def test_a_short_yes_to_a_send_request_is_only_an_acknowledgement(self):
        for reply in ('Yes', 'Yes, I will.', 'Yes, I will.\n\nThis electronic message is intended to be for the use only of the named recipient.', 'Sure, will send it', "Yes I'll send it"):
            self.assertTrue(t.is_ack(reply, self.ASK), reply)

    def test_yes_still_answers_a_yes_no_question_and_a_delivery_is_an_answer(self):
        self.assertFalse(t.is_ack('Yes', 'Can you confirm the delivery date is Friday?'))
        self.assertFalse(t.is_ack('Yes', None))
        self.assertFalse(t.is_ack('Yes, attached. Total $12,400.', self.ASK))
        self.assertFalse(t.is_ack('Q1 vendor costs: $8,900', self.ASK))


class GroupThreadTests(unittest.TestCase):
    """U7: a group request, short replies, then a follow up to one person in the same conversation."""
    def thread(self):
        group = sent('G', '2026-12-03T13:03:00Z', to=('k@gmail.com', 'sam@mail.example', 'd@corp.com', 'n@corp.com'), subject='Q1 vendor review')
        group['bodyPreview'] = 'Hi all, can each of you send me your Q1 vendor costs by Monday? Thanks, Kishan'
        r1 = inbound('G', '2026-12-03T13:04:00Z', subject='RE: Q1 vendor review', sender='sam@mail.example', read=True)
        r1['from'] = {'emailAddress': {'address': 'sam@mail.example', 'name': 'Sam Lee'}}
        r1['bodyPreview'] = 'Yes, I will.'
        r2 = inbound('G', '2026-12-03T13:05:00Z', subject='RE: Q1 vendor review', sender='n@corp.com', read=True)
        r2['from'] = {'emailAddress': {'address': 'n@corp.com', 'name': 'Priya Shah'}}
        r2['bodyPreview'] = 'Yes'
        follow = sent('G', '2026-12-03T13:10:00Z', to=('sam@mail.example',), subject='Re: Q1 vendor review')
        follow['bodyPreview'] = 'Thanks. Does that include the support contract renewal?'
        return t.triage([group, r1, r2, follow])

    def test_a_follow_up_to_one_person_keeps_the_group_request(self):
        row = self.thread()['awaiting'][0]
        self.assertEqual(row['to'], ['k@gmail.com', 'sam@mail.example', 'd@corp.com', 'n@corp.com'])
        self.assertEqual(row['subject'], 'Q1 vendor review')
        self.assertEqual(row['sent'], '2026-12-03T13:03:00Z')
        self.assertEqual([(r['from'], r['ack']) for r in row['repliesAfter']], [('sam@mail.example', True), ('n@corp.com', True)])

    def test_display_names_from_the_thread_are_kept(self):
        out = self.thread()
        self.assertEqual(out['awaiting'][0]['names'], {'sam@mail.example': 'Sam Lee', 'n@corp.com': 'Priya Shah'})
        self.assertIn('to k@gmail.com,Sam Lee <sam@mail.example>,d@corp.com,Priya Shah <n@corp.com>', '\n'.join(t.render(out, 1)))

    def test_a_recipient_is_named_from_any_mail_in_the_window(self):
        ask = sent('N', '2026-12-03T13:03:00Z', to=('k@gmail.com',), subject='Numbers')
        ask['bodyPreview'] = 'Can you send me the numbers?'
        other = inbound('O', '2026-12-02T09:00:00Z', subject='Hello', sender='k@gmail.com')
        other['from'] = {'emailAddress': {'address': 'k@gmail.com', 'name': 'Alex Kim'}}
        row = t.triage([ask, other])['awaiting'][0]
        self.assertEqual(row['names'], {'k@gmail.com': 'Alex Kim'})

    def test_a_promise_in_an_older_reply_of_the_thread_is_kept(self):
        row = self.thread()['conversations'][0]
        self.assertEqual(row['promises'], ['Yes, I will.'])

    def test_the_thread_knows_your_request_had_a_date(self):
        self.assertTrue(self.thread()['conversations'][0]['requestDated'])
        self.assertTrue(self.thread()['conversations'][0]['answersRequest'])

    def test_the_table_names_who_made_each_promise(self):
        out = self.thread()
        self.assertEqual(out['conversations'][0]['promisers'], ['sam@mail.example'])
        self.assertIn('promises 1 by Sam Lee', '\n'.join(t.render(out, 1)))

    def test_a_promise_nobody_followed_up_is_open(self):
        self.assertEqual(self.thread()['conversations'][0]['openPromises'], 1)


class FullTextTests(unittest.TestCase):
    def test_bodies_replace_the_preview_and_mark_the_row_read(self):
        m = inbound('Q', '2026-11-04T09:00:00Z', subject='Q1 hiring plan')
        m['bodyPreview'] = 'Hi Kishan, a long update about the lease. ' * 7
        res = t.triage([m], bodies={'I1': '<p>' + m['bodyPreview'] + '</p><p>One thing I do need from you: the hiring plan.</p>'})
        row = res['conversations'][0]
        self.assertTrue(row['readFull'] and row['asks'] and row['previewCut'])
        self.assertIn('|full|ask|', t.render(res, 1)[1])

    def test_without_bodies_a_cut_row_says_cut(self):
        m = inbound('Q', '2026-11-04T09:00:00Z')
        m['bodyPreview'] = 'x ' * 200
        res = t.triage([m])
        self.assertFalse(res['conversations'][0]['readFull'])
        self.assertIn('|cut|', t.render(res, 1)[1])

    def test_plain_strips_html_and_entities(self):
        self.assertEqual(' '.join(t.plain('<style>p{}</style><p>Fish &amp; chips</p><br>x').split()), 'Fish & chips x')

    def test_load_bodies_ignores_a_missing_or_bad_file(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(t.load_bodies(os.path.join(d, 'none.json')), {})
            p = os.path.join(d, 'b.json')
            with open(p, 'w') as f:
                json.dump({'I1': 'text', 'I2': 5}, f)
            self.assertEqual(t.load_bodies(p), {'I1': 'text'})


def event(subject, start, end, attendees=(), all_day=False, show='busy', cancelled=False):
    return {'subject': subject, 'start': {'dateTime': start + ':00.0000000', 'timeZone': 'Asia/Kolkata'},
            'end': {'dateTime': end + ':00.0000000', 'timeZone': 'Asia/Kolkata'}, 'isAllDay': all_day, 'isCancelled': cancelled,
            'showAs': show, 'attendees': [{'name': a, 'address': a} for a in attendees],
            'webLink': 'https://outlook.office365.com/owa/?itemid=x&path=/calendar/item'}


CALENDAR = [event('Project Falcon kickoff', '2026-12-03T09:00', '2026-12-03T10:00', ['alice.morgan.test@mail.example', 'bob.singh.test@mail.example']),
            event('Client call', '2026-12-03T10:00', '2026-12-03T11:00', ['dana.whitfield.test@mail.example']),
            event('Internal sync', '2026-12-03T10:00', '2026-12-03T11:00'),
            event('Design review', '2026-12-03T14:00', '2026-12-03T15:00'),
            event('Design review - mobile', '2026-12-04T11:00', '2026-12-04T12:00'),
            event('Offsite day', '2026-12-07T00:00', '2026-12-08T00:00', all_day=True, show='free'),
            event('All-hands', '2026-12-07T15:00', '2026-12-07T16:00'),
            event('Canceled: Project discussion', '2026-12-04T09:00', '2026-12-04T10:00', cancelled=True)]


def calendar_file(directory, name='2fbe9c5f.json', events=None):
    path = os.path.join(directory, name)
    with open(path, 'w', encoding='utf-8') as fh:
        json.dump({'result': {'value': CALENDAR if events is None else events, 'nextPageToken': None}}, fh)
    return os.path.join(directory, '*.json')


class MeetingTests(unittest.TestCase):
    def test_meeting_phrases(self):
        cases = {'Can you finish the deck before the client call?': ['client call'], 'Send the mockups ahead of the design review.': ['design review'],
                 "Present the results at Monday's all-hands.": ['all-hands'], 'Please send it for review.': [], 'Confirm before the sync.': ['sync'],
                 'Add risks to the Project Falcon kickoff agenda.': []}
        for text, want in cases.items():
            with self.subTest(text=text):
                self.assertEqual(t.meeting_phrases(text), want)

    def test_events_are_found_by_shape_and_cancelled_ones_dropped(self):
        with tempfile.TemporaryDirectory() as d:
            events, files = t.load_events([calendar_file(d)])
        self.assertEqual(len(files), 1)
        self.assertEqual([e['title'] for e in events][:3], ['Project Falcon kickoff', 'Client call', 'Internal sync'])
        self.assertNotIn('Canceled: Project discussion', [e['title'] for e in events])
        self.assertEqual(events[1]['attendees'], ['dana.whitfield.test@mail.example'])
        self.assertTrue(next(e for e in events if e['title'] == 'Offsite day')['allDay'])

    def test_mail_files_hold_no_events(self):
        with tempfile.TemporaryDirectory() as d:
            mail_file(d, 'OUTLOOK_LIST_MESSAGES_1.json', [inbound('A', '2026-11-04T09:00:00Z')])
            self.assertEqual(t.load_events([os.path.join(d, '*.json')]), ([], []))

    def test_matching_clashes_and_back_to_back(self):
        with tempfile.TemporaryDirectory() as d:
            events, _ = t.load_events([calendar_file(d)])
        title = {e['title']: e for e in events}
        self.assertEqual([e['title'] for e in t.match_meetings('design review', events)], ['Design review', 'Design review - mobile'])
        self.assertEqual([e['title'] for e in t.match_meetings('all-hands', events)], ['All-hands'])
        self.assertEqual(t.match_meetings('vendor review', events), [])
        self.assertEqual([e['title'] for e in t.clashes(title['Client call'], events)], ['Internal sync'])
        self.assertEqual([e['title'] for e in t.back_to_back(title['Project Falcon kickoff'], events)], ['Client call', 'Internal sync'])
        self.assertEqual(t.clashes(title['Offsite day'], events), [])


BANNER = '<p>CAUTION: This email originated from outside the organization. Do not click links or open attachments unless you recognize the sender and know the content is safe.</p>'


class FetchedTextTests(unittest.TestCase):
    """The script reads the saved Get email message results itself, so a shortened copy in bodies.json cannot hide a request."""
    LONG = 'Hi Kishan, notes from the operations review so we have them in one place. ' * 5

    def long_mail(self):
        m = inbound('Q', '2026-11-04T09:00:00Z', subject='Notes from the operations review')
        m['bodyPreview'] = self.LONG[:255]
        return m

    def test_the_fetched_text_wins_over_a_shortened_copy(self):
        m = self.long_mail()
        full = f'<p>{self.LONG}</p><p>Please send me the headcount numbers by end of day today.</p>{BANNER}'
        row = t.triage([m], bodies={'I1': self.LONG}, fetched={m['id']: full})['conversations'][0]
        self.assertTrue(row['readFull'] and row['asks'] and row['dated'])

    def test_the_outside_sender_banner_is_no_ask(self):
        m = self.long_mail()
        row = t.triage([m], fetched={m['id']: f'<p>{self.LONG}</p>{BANNER}'})['conversations'][0]
        self.assertTrue(row['readFull'])
        self.assertFalse(row['asks'])

    def test_load_fetched_finds_the_body_at_any_depth(self):
        with tempfile.TemporaryDirectory() as d:
            for name, data in (('a', {'data': {'message': {'id': 'M1', 'body': {'contentType': 'html', 'content': '<p>One</p>'}}}}),
                               ('b', [{'id': 'M2', 'body': 'Two'}]), ('c', {'id': 'M3', 'body': {'content': ''}})):
                with open(os.path.join(d, name + '.json'), 'w') as f:
                    json.dump(data, f)
            with open(os.path.join(d, 'bad.json'), 'w') as f:
                f.write('{')
            self.assertEqual(t.load_fetched(os.path.join(d, '*.json')), {'M1': '<p>One</p>', 'M2': 'Two'})


class TwoPromisesTests(unittest.TestCase):
    def test_two_dated_things_in_one_sentence_are_two_promises(self):
        self.assertEqual(t.promise_sentences('I will send the invoice by Friday and the signed contract by Monday.'),
                         ['I will send the invoice by Friday', 'the signed contract by Monday.'])

    def test_one_promise_with_an_and_stays_one(self):
        for text in ('I will send the invoice and the contract by Friday.', 'I will be there on Monday and Tuesday morning.',
                     'I will check with Bob and Carol and reply by Friday.'):
            self.assertEqual(len(t.promise_sentences(text)), 1, text)


class KeptElsewhereTests(unittest.TestCase):
    """Outlook can put a delivery in a conversation of its own, the same subject from the same person still shows the promise was kept."""

    def pair(self, sender='carol@x.com', subject='Re: Deck for the board call', preview='Here is the deck as promised.', at='2026-11-04T09:00:00Z'):
        a = inbound('A', '2026-11-04T09:00:00Z', subject='Deck for the board call', sender='carol@x.com')
        a['bodyPreview'] = "I'll send you the deck before the board call on Wednesday."
        b = inbound('B', at, subject=subject, sender=sender)
        b['bodyPreview'] = preview
        return {r['cid']: r for r in t.triage([a, b])['conversations']}['A']['openPromises']

    def test_a_delivery_in_another_conversation_closes_it(self):
        self.assertEqual(self.pair(), 0)

    def test_another_person_subject_promise_or_an_older_mail_does_not(self):
        self.assertEqual(self.pair(sender='bob@x.com'), 1)
        self.assertEqual(self.pair(subject='Lunch'), 1)
        self.assertEqual(self.pair(preview="I'll send the deck on Tuesday."), 1)
        self.assertEqual(self.pair(at='2026-11-03T09:00:00Z'), 1)


if __name__ == '__main__':
    unittest.main()


class RunWindowTests(unittest.TestCase):
    """A rerun in the same chat reads only the tool results saved since this run started (the marker file written at Step 1)."""

    def marker(self, d, value):
        path = os.path.join(d, 'run_started')
        with open(path, 'w', encoding='utf-8') as fh:
            fh.write(value)
        return mock.patch.dict(os.environ, {'BOARD_RUN_STARTED_FILE': path})

    def test_load_mail_skips_lists_saved_before_this_run(self):
        with tempfile.TemporaryDirectory() as d:
            mail_file(d, 'OUTLOOK_LIST_MESSAGES_0.json', [inbound('A', '2026-11-04T09:00:00Z')], mtime=1000)
            mail_file(d, 'OUTLOOK_LIST_MESSAGES_1.json', [inbound('B', '2026-11-04T10:00:00Z')], mtime=2000)
            with self.marker(d, '1500'):
                got = t.load_mail(os.path.join(d, 'OUTLOOK_LIST_MESSAGES_*.json'))
        self.assertEqual([m['conversationId'] for m in got], ['B'])

    def test_unpaged_ignores_a_cut_page_from_an_earlier_run(self):
        with tempfile.TemporaryDirectory() as d:
            mail_file(d, 'OUTLOOK_LIST_MESSAGES_0.json', [inbound(f'C{i}', '2026-11-04T09:00:00Z') for i in range(50)], mtime=1000)
            with self.marker(d, '1500'):
                self.assertEqual(t.unpaged(os.path.join(d, 'OUTLOOK_LIST_MESSAGES_*.json')), [])

    def test_load_events_skips_calendar_saved_before_this_run(self):
        with tempfile.TemporaryDirectory() as d:
            pattern = calendar_file(d, 'old.json')
            os.utime(os.path.join(d, 'old.json'), (1000, 1000))
            with self.marker(d, '1500'):
                events, files = t.load_events([pattern])
        self.assertEqual((events, files), ([], []))

    def test_no_marker_reads_every_file(self):
        with tempfile.TemporaryDirectory() as d:
            mail_file(d, 'OUTLOOK_LIST_MESSAGES_0.json', [inbound('A', '2026-11-04T09:00:00Z')], mtime=1000)
            with mock.patch.dict(os.environ, {'BOARD_RUN_STARTED_FILE': os.path.join(d, 'missing')}):
                got = t.load_mail(os.path.join(d, 'OUTLOOK_LIST_MESSAGES_*.json'))
        self.assertEqual([m['conversationId'] for m in got], ['A'])
