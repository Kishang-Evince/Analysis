import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, '..', 'scripts')
sys.path.insert(0, SCRIPTS)
import board_gate as g  # noqa: E402
import triage as t  # noqa: E402
from test_triage import inbound, sent, mail_file, calendar_file  # noqa: E402


def result_of(*messages):
    return t.triage(list(messages))


def two_rows():
    return result_of(inbound('A', '2026-11-04T10:00:00Z', subject='Audit evidence'), inbound('B', '2026-11-04T09:00:00Z', subject='Newsletter'))


class MissingTests(unittest.TestCase):
    def test_every_row_a_card_or_classified_gives_nothing_missing(self):
        out = g.missing(two_rows(), {'A'}, {'I2': 'INFO: newsletter, no ask'})
        self.assertEqual(out, [])

    def test_unclassified_row_is_reported_with_label_and_subject(self):
        out = g.missing(two_rows(), {'A'}, {})
        self.assertEqual(out, [('I2', 'Newsletter')])

    def test_blank_reason_does_not_count(self):
        out = g.missing(two_rows(), {'A'}, {'I2': '   '})
        self.assertEqual(out, [('I2', 'Newsletter')])

    def test_short_reason_is_rejected(self):
        for reason in ('INFO: noise', 'INFO: no ask', 'INFO: none'):
            out = g.missing(two_rows(), {'A'}, {'I2': reason})
            self.assertEqual(out, [('I2', 'Newsletter (reason too short or repeated)')], reason)

    def test_same_reason_on_more_than_three_rows_is_rejected(self):
        res = result_of(*[inbound(f'C{i}', f'2026-11-04T0{i}:00:00Z', subject=f'Mail {i}') for i in range(1, 6)])
        same = {f'I{i}': 'INFO: not actionable or surfaced as a card' for i in range(1, 6)}
        out = g.missing(res, set(), same)
        self.assertEqual(sorted(label for label, _ in out), ['I1', 'I2', 'I3', 'I4', 'I5'])
        self.assertTrue(all(subject.endswith('(reason too short or repeated)') for _, subject in out))

    def test_same_reason_on_three_rows_is_allowed(self):
        res = result_of(*[inbound(f'C{i}', f'2026-11-04T0{i}:00:00Z', subject=f'Mail {i}') for i in range(1, 4)])
        same = {f'I{i}': 'INFO: automated product newsletter' for i in range(1, 4)}
        self.assertEqual(g.missing(res, set(), same), [])

    def test_repeat_is_judged_case_and_space_insensitive(self):
        res = result_of(*[inbound(f'C{i}', f'2026-11-04T0{i}:00:00Z', subject=f'Mail {i}') for i in range(1, 6)])
        same = {'I1': 'INFO: Automated product newsletter', 'I2': 'INFO: automated  product newsletter', 'I3': 'INFO: AUTOMATED PRODUCT NEWSLETTER',
                'I4': 'INFO: automated product newsletter ', 'I5': 'info: automated product newsletter'}
        self.assertEqual(len(g.missing(res, set(), same)), 5)

    def test_ignored_category_counts_as_accounted(self):
        res = result_of(inbound('A', '2026-11-04T10:00:00Z'), inbound('B', '2026-11-04T09:00:00Z', cats=['Brief: Ignored']))
        self.assertEqual(g.missing(res, {'A'}, {}), [])

    def test_sent_row_needs_a_card_or_a_reason(self):
        res = result_of(sent('W1', '2026-11-04T10:00:00Z', subject='Headcount'))
        self.assertEqual(g.missing(res, set(), {}), [('W1', 'Headcount')])
        self.assertEqual(g.missing(res, {'W1'}, {}), [])
        self.assertEqual(g.missing(res, set(), {'W1': 'INFO: answered by phone'}), [])

    def test_card_cids_read_from_all_sections_and_ignored_rows(self):
        board = {'must': [{'cid': 'A'}], 'waitingYou': [{'cid': 'B'}], 'waiting': [{'cid': 'C'}], 'review': [{'cid': 'D'}],
                 'ignored': [{'n': 1, 'subject': 'S', 'cards': [{'section': 'must', 'index': 0, 'card': {'cid': 'E'}}]}]}
        self.assertEqual(g.card_cids(board), {'A', 'B', 'C', 'D', 'E'})

    def test_labels_match_the_triage_table(self):
        res = two_rows()
        res['awaiting'] = t.triage([sent('W1', '2026-11-04T10:00:00Z')])['awaiting']
        self.assertEqual([lab for lab, _ in g.labelled(res)], ['I1', 'I2', 'W1'])


class ReasonCodeTests(unittest.TestCase):
    def rows(self):
        return result_of(inbound('A', '2026-11-04T10:00:00Z', subject='Training plan sign-off'),
                         inbound('B', '2026-11-04T09:00:00Z', subject='Audit evidence'),
                         inbound('C', '2026-11-03T09:00:00Z', subject='Re: Audit evidence'),
                         sent('B', '2026-11-04T11:00:00Z', to=('x@y.com',), subject='Audit evidence'))

    def problems(self, classified):
        return dict((subject, subject) for _, subject in g.missing(self.rows(), set(), classified))

    def test_reason_without_a_code_is_refused(self):
        out = self.problems({'I1': 'direct training signoff request'})
        self.assertTrue(any(k.startswith('Training plan sign-off') and g.CODE_NOTE in k for k in out), out)

    def test_unknown_code_is_refused(self):
        out = self.problems({'I1': 'REQUEST: direct training signoff request'})
        self.assertTrue(any(k.startswith('Training plan sign-off') and g.CODE_NOTE in k for k in out), out)

    def test_dup_needs_another_conversation_with_the_same_subject(self):
        out = self.problems({'I1': 'DUP: same as the other plan mail'})
        self.assertTrue(any('DUP needs' in k for k in out), out)

    def test_dup_is_fine_with_a_twin(self):
        res = self.rows()
        labels = {r['subject']: l for l, r in g.labelled(res) if l.startswith('I')}
        gaps = g.missing(res, set(), {labels['Audit evidence']: 'DUP: newer copy of the audit mail'})
        self.assertFalse(any('DUP needs' in s for _, s in gaps))

    def test_replied_needs_a_sent_message_after_the_newest_mail(self):
        out = self.problems({'I1': 'REPLIED: answered by mail already'})
        self.assertTrue(any('REPLIED needs' in k for k in out), out)

    def test_replied_is_fine_when_a_sent_message_is_newer(self):
        res = self.rows()
        labels = {r['subject']: l for l, r in g.labelled(res) if l.startswith('I')}
        gaps = g.missing(res, set(), {labels['Audit evidence']: 'REPLIED: answered by mail already'})
        self.assertFalse(any('REPLIED needs' in s for _, s in gaps))

    def test_auto_code_on_a_human_row_is_refused(self):
        out = self.problems({'I1': 'AUTO: automated product notice here'})
        self.assertTrue(any('AUTO needs' in k for k in out), out)

    def test_ack_and_info_need_no_fact(self):
        out = self.problems({'I1': 'ACK: only says thanks for the file'})
        self.assertFalse(any(k.startswith('Training plan sign-off') for k in out), out)


class RequestWordTests(unittest.TestCase):
    def gaps(self, reason):
        res = result_of(inbound('A', '2026-11-04T10:00:00Z', subject='Training plan sign-off'))
        return g.missing(res, set(), {'I1': reason})

    def test_info_reason_that_names_a_request_needs_a_card(self):
        for reason in ('INFO: direct training signoff request', 'ACK: asks for the file again', 'INFO: requests a call back'):
            self.assertTrue(any(g.REQUEST_NOTE in s for _, s in self.gaps(reason)), reason)

    def test_no_ask_wording_is_fine(self):
        for reason in ('INFO: no ask, outage notice only', 'ACK: thanks, without a request', 'INFO: nothing was asked here'):
            self.assertEqual(self.gaps(reason), [], reason)


class LaterCodeTests(unittest.TestCase):
    def gaps(self, **kw):
        res = result_of(inbound('A', '2026-11-04T10:00:00Z', subject='Training plan sign-off'))
        return g.missing(res, set(), {'I1': 'LATER: section hidden by a SHOW_ setting'}, **kw)

    def test_later_is_refused_on_a_full_board(self):
        self.assertTrue(any(g.LATER_NOTE in s for _, s in self.gaps()))

    def test_later_is_fine_on_a_board_that_hides_on_purpose(self):
        self.assertEqual(self.gaps(scoped=True), [])

    def test_only_the_partial_flag_counts_as_scoped(self):
        self.assertTrue(g.is_scoped({'partial': True}))
        self.assertFalse(g.is_scoped({}))
        self.assertFalse(g.is_scoped({'mode': 'end-of-day'}))


class AutomatedTests(unittest.TestCase):
    def auto_rows(self):
        return result_of(inbound('A', '2026-11-04T10:00:00Z', subject='Audit evidence'),
                         inbound('B', '2026-11-04T09:00:00Z', subject='Gemini is here', sender='noreply@glean.com'),
                         inbound('C', '2026-11-04T08:00:00Z', subject='Automatic reply: Request', sender='x@y.com'),
                         inbound('D', '2026-11-04T07:00:00Z', subject='Tips', sender='microsoftcopilotupdates@microsoft.com'))

    def test_automated_rows_are_flagged_in_the_result(self):
        flags = [r['auto'] for r in self.auto_rows()['conversations']]
        self.assertEqual(flags, [False, True, True, True])

    def test_automated_row_needs_no_card_and_no_reason(self):
        self.assertEqual(g.missing(self.auto_rows(), {'A'}, {}), [])

    def test_card_for_automated_row_is_reported(self):
        self.assertEqual(g.automated_cards(self.auto_rows(), {'A', 'B', 'C'}), [('I2', 'Gemini is here'), ('I3', 'Automatic reply: Request')])

    def test_table_line_carries_the_auto_word(self):
        lines = t.render(self.auto_rows(), 1)
        self.assertIn('|auto|', lines[2])
        self.assertIn('|human|', lines[1])


def promise_sent(cid, subject, preview, when='2026-11-04T10:00:00Z'):
    m = sent(cid, when, subject=subject)
    m['bodyPreview'] = preview
    return m


def promise_in(cid, subject, preview, when='2026-11-04T09:00:00Z'):
    m = inbound(cid, when, subject=subject)
    m['bodyPreview'] = preview
    return m


class CommitmentGapTests(unittest.TestCase):
    def test_a_sent_promise_with_no_commitment_row_is_a_gap(self):
        res = result_of(promise_sent('F', 'Revised forecast', "I'll send the forecast by Friday."))
        self.assertEqual(g.commitment_gaps(res, {'commitments': {'mine': [], 'others': []}}, {}),
                         [('W1', 'Revised forecast (1 promise, no commitment row with this cid)')])

    def test_a_commitment_row_with_the_cid_clears_it(self):
        res = result_of(promise_sent('F', 'Revised forecast', "I'll send the forecast by Friday."))
        board = {'commitments': {'mine': [{'who': 'Dana', 'what': 'Send the forecast to Dana', 'cid': 'F'}], 'others': []}}
        self.assertEqual(g.commitment_gaps(res, board, {}), [])

    def test_a_mail_with_three_promises_needs_three_rows(self):
        res = result_of(promise_in('C', 'Contract status', "We'll respond next week. I will approve the terms by Monday. I will get back to you on pricing."))
        board = {'commitments': {'mine': [], 'others': [{'who': 'Bob', 'what': 'Bob: approve', 'cid': 'C'}]}}
        self.assertEqual(g.commitment_gaps(res, board, {}),
                         [('I1', 'Contract status (3 promises, 1 commitment row, write one row per promise)')])

    def test_a_thread_whose_newest_sent_message_has_no_promise_needs_nothing(self):
        res = result_of(promise_sent('K', 'Leadership deck', "I'll share the deck tomorrow.", when='2026-11-04T09:00:00Z'),
                        promise_sent('K', 'Re: Leadership deck', 'Here is the leadership deck as promised.', when='2026-11-04T11:00:00Z'))
        self.assertEqual(g.commitment_gaps(res, {'commitments': {'mine': [], 'others': []}}, {}), [])

    def test_a_kept_reason_clears_the_gap(self):
        res = result_of(promise_sent('F', 'Revised forecast', "I'll send the forecast by Friday."))
        self.assertEqual(g.commitment_gaps(res, {}, {'W1': 'KEPT: the forecast was sent the next day'}), [])

    def test_a_commitment_that_names_the_user_is_a_gap(self):
        res = result_of(promise_sent('F', 'Revised forecast', 'Thanks.'))
        res['me_name'] = 'Kishan Gajipara'
        board = {'commitments': {'mine': [{'who': 'Kishan Gajipara', 'what': 'Review the terms', 'cid': 'F'}], 'others': []}}
        gaps = g.commitment_gaps(res, board, {})
        self.assertEqual(len(gaps), 1)
        self.assertIn('who is the user, name the other person', gaps[0][1])

    def test_a_row_tracked_under_commitments_is_labelled_so_in_left_out(self):
        res = result_of(promise_sent('F', 'Revised forecast', "I'll send the forecast by Friday."))
        rows = g.excluded(res, set(), {}, {'F'})
        self.assertEqual((rows[0]['code'], rows[0]['reason']), ('COMMIT', 'Tracked under Commitments'))

    def test_the_gate_refuses_a_board_with_a_missing_commitment(self):
        d = tempfile.mkdtemp()
        mail_file(d, 'OUTLOOK_LIST_MESSAGES_1.json', [promise_sent('F', 'Revised forecast', "I'll send the forecast by Friday.")])
        board = os.path.join(d, 'board.json')
        with open(board, 'w') as f:
            json.dump({'must': [], 'commitments': {'mine': [], 'others': []}}, f)
        cls = os.path.join(d, 'classified.json')
        with open(cls, 'w') as f:
            json.dump({'W1': 'INFO: a status note with no request in it'}, f)
        env = dict(os.environ, TRIAGE_MAIL_GLOB=os.path.join(d, 'OUTLOOK_LIST_MESSAGES_*.json'), BOARD_GATE_BOARD=board, BOARD_GATE_CLASSIFIED=cls)
        proc = subprocess.run([sys.executable, os.path.join(SCRIPTS, 'board_gate.py')], capture_output=True, text=True, env=env)
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertIn('W1|Revised forecast (1 promise, no commitment row with this cid)', proc.stdout)
        self.assertIn('one commitment row per promise', proc.stdout)


class CutPreviewTests(unittest.TestCase):
    NOTE = ' (the preview was cut off, read the full message with Get email message and save its whole text in bodies.json under this label, the preview itself is refused, then run the gate again)'

    def test_info_on_a_cut_off_preview_needs_its_full_text_saved(self):
        row = {'previewCut': True, 'auto': False}
        self.assertEqual(g.code_problem(row, 'INFO: read in full, only an update on the lease'), self.NOTE)
        self.assertEqual(g.code_problem(dict(row, readFull=True), 'INFO: only an update on the lease'), '')
        self.assertEqual(g.code_problem({'previewCut': False}, 'INFO: no request in this message'), '')

    def test_a_cut_off_automated_mail_needs_nothing(self):
        m = promise_in('N', 'Weekly digest', 'x' * 260)
        m['from'] = {'emailAddress': {'address': 'newsletter@x.com'}}
        self.assertEqual(g.missing(result_of(m), set(), {}), [])


class ReviewFixTests(unittest.TestCase):
    def test_an_ask_in_a_thread_that_also_holds_my_promise_still_needs_a_card_or_reason(self):
        res = result_of(promise_sent('X', 'Deck', "I'll send the deck.", when='2026-11-04T09:00:00Z'),
                        promise_in('X', 'Re: Deck', 'Can you also review the contract?', when='2026-11-04T10:00:00Z'))
        board = {'commitments': {'mine': [{'who': 'Bob', 'what': 'Send the deck to Bob', 'cid': 'X'}], 'others': []}}
        self.assertEqual([lbl for lbl, _ in g.missing(res, set(), {}, accounted=g.promise_labels(res, board))], ['I1'])

    def test_my_promise_thread_is_accounted_for_the_sent_line(self):
        res = result_of(promise_sent('F', 'Revised forecast', "I'll send the forecast by Friday."))
        board = {'commitments': {'mine': [{'who': 'Dana', 'what': 'Send the forecast to Dana', 'cid': 'F'}], 'others': []}}
        self.assertEqual(g.missing(res, set(), {}, accounted=g.promise_labels(res, board)), [])

    def test_nopromise_clears_a_false_positive_honestly(self):
        res = result_of(promise_sent('F', 'Update', "I'll be the contact while Sam is away, not a task."))
        res['awaiting'][0]['promises'] = ['forced false positive']
        self.assertEqual(g.commitment_gaps(res, {}, {'W1': 'NOPROMISE: only says who to contact, nothing to deliver'}), [])
        self.assertEqual(g.code_problem(res['awaiting'][0], 'NOPROMISE: only says who to contact, nothing to deliver'), '')

    def test_kept_and_nopromise_are_refused_on_a_line_with_no_promise(self):
        for reason in ('KEPT: sent the deck already', 'NOPROMISE: nothing to deliver here'):
            self.assertIn('only for a line with promises', g.code_problem({'promises': []}, reason))

    def test_an_ignored_thread_needs_no_commitment_row(self):
        m = promise_in('Z', 'Old thing', "I'll send it Friday.")
        m['categories'] = ['Brief: Ignored']
        self.assertEqual(g.commitment_gaps(result_of(m), {}, {}), [])


class RoundTwoTests(unittest.TestCase):
    def test_an_inbound_line_keeps_its_own_reason_in_left_out_even_with_a_commitment_row(self):
        res = result_of(promise_in('Q', 'Q1 hiring plan', 'I will share the notes once they are final. Please send me the plan.'))
        rows = g.excluded(res, set(), {'I1': 'INFO: read in full, only an update'}, {'Q'})
        self.assertEqual((rows[0]['code'], rows[0]['reason']), ('INFO', 'read in full, only an update'))

    def test_a_sent_line_on_a_mine_row_still_shows_in_commitments(self):
        res = result_of(promise_sent('F', 'Revised forecast', "I'll send the forecast by Friday."))
        self.assertEqual(g.excluded(res, set(), {}, {'F'})[0]['code'], 'COMMIT')

    def test_a_commitment_whose_person_is_an_email_address_is_a_gap(self):
        res = result_of(promise_sent('F', 'Revised forecast', "I'll send the forecast by Friday."))
        board = {'commitments': {'mine': [{'who': 'dana.whitfield.test@mail.example', 'what': 'Send the forecast', 'cid': 'F'}], 'others': []}}
        gaps = g.commitment_gaps(res, board, {})
        self.assertEqual(len(gaps), 1)
        self.assertIn("who is an email address, write the person's name", gaps[0][1])

    def test_more_rows_than_promises_is_a_gap(self):
        res = result_of(promise_in('C', 'Contract status', "We'll respond next week. I will approve the terms by Monday. I will get back to you on pricing."))
        rows = [{'who': 'Bob Singh', 'what': w, 'cid': 'C'} for w in ('respond', 'feedback next week', 'approve', 'pricing')]
        self.assertEqual(g.commitment_gaps(res, {'commitments': {'mine': [], 'others': rows}}, {}),
                         [('I1', 'Contract status (3 promises, 4 commitment rows, write exactly one row per promise)')])


class SentAskGateTests(unittest.TestCase):
    NOTE = g.SENT_ASK_NOTE

    def test_info_on_an_unanswered_sent_ask_is_refused(self):
        res = result_of(promise_sent('V', 'Vendor quote', 'Can you send the vendor quote by Thursday?'))
        self.assertEqual(g.missing(res, set(), {'W1': 'INFO: thread review found no open response obligation'}),
                         [('W1', 'Vendor quote' + self.NOTE)])

    def test_a_card_or_an_answered_ask_needs_nothing(self):
        res = result_of(promise_sent('V', 'Vendor quote', 'Can you send the vendor quote by Thursday?', when='2026-11-04T09:00:00Z'),
                        promise_in('V', 'Re: Vendor quote', 'Attached.', when='2026-11-04T11:00:00Z'))
        self.assertEqual(g.code_problem(res['awaiting'][0], 'INFO: the vendor sent the quote already'), '')
        res2 = result_of(promise_sent('V', 'Vendor quote', 'Can you send the vendor quote by Thursday?'))
        self.assertEqual(g.missing(res2, {'V'}, {}), [])

    def test_noask_clears_a_sent_line_whose_please_is_not_an_open_request(self):
        res = result_of(promise_sent('R', 'Re: Support rota Thursday', "Sorry, I can't cover the rota on Thursday after all. Please ask Bob instead."))
        self.assertEqual(g.missing(res, set(), {'W1': 'NOASK: withdraws my own offer, nothing is asked of Alice'}), [])
        self.assertFalse(res['awaiting'][0]['asks'])  # the withdrawal is no ask, so INFO also clears it and no card is forced
        self.assertEqual(g.missing(res, set(), {'W1': 'INFO: withdraws my own offer, nothing is asked of Alice'}), [])
        self.assertEqual(g.code_problem({'asks': False}, 'NOASK: nothing asked here at all'), '')

    def test_a_sent_line_with_no_ask_keeps_info(self):
        res = result_of(promise_sent('D', 'Leadership deck', 'Here is the leadership deck as promised.'))
        self.assertEqual(g.missing(res, set(), {'W1': 'INFO: delivery message, nothing asked of anyone'}), [])


class InboundAskGateTests(unittest.TestCase):
    NOTE = ' (this mail asks you for something, it needs a card, or NOASK: <words> when nothing is really asked of you)'

    def test_info_on_a_direct_inbound_ask_is_refused(self):
        row = {'from': 'dana@x.com', 'asks': True, 'direct': True, 'sentAfter': False}
        self.assertEqual(g.code_problem(row, 'INFO: proposal delivery item, read in full'), self.NOTE)

    def test_a_reply_cc_or_noask_lets_it_pass(self):
        self.assertEqual(g.code_problem({'from': 'd', 'asks': True, 'direct': True, 'sentAfter': True}, 'INFO: answered by my reply on Monday'), '')
        self.assertEqual(g.code_problem({'from': 'd', 'asks': True, 'direct': False, 'sentAfter': False}, 'INFO: I am only on Cc here'), '')
        self.assertEqual(g.code_problem({'from': 'd', 'asks': True, 'direct': True}, 'NOASK: a rhetorical question in a newsletter'), '')


class RoundFourTests(unittest.TestCase):
    def test_nopromise_or_kept_on_a_cut_off_preview_needs_a_full_read(self):
        row = {'from': 'c', 'previewCut': True, 'promises': ['I will share the notes.']}
        for reason in ('NOPROMISE: read in full, conditional notes promise', 'KEPT: notes already shared'):
            self.assertIn('bodies.json', g.code_problem(row, reason))
        self.assertEqual(g.code_problem(dict(row, readFull=True), 'NOPROMISE: the notes promise is made to Priya, not to you'), '')
        self.assertIn('still a promise', g.code_problem(dict(row, readFull=True), 'NOPROMISE: the notes offer is conditional'))

    def test_a_card_whose_person_or_recipients_is_an_address_is_a_gap(self):
        board = {'must': [{'person': 'Dana Whitfield', 'subject': 'Board pack'}],
                 'waiting': [{'recipients': 'vendor.sales.test@mail.example', 'subject': 'Vendor quote'}]}
        self.assertEqual(g.address_name_gaps(board), [('card', "Vendor quote (the name is an email address, write the person's name)")])


class CommitmentAccountedTests(unittest.TestCase):
    def test_a_thread_on_a_commitment_row_needs_no_reason_and_is_listed_as_in_commitments(self):
        d = tempfile.mkdtemp()
        mail_file(d, 'OUTLOOK_LIST_MESSAGES_1.json', [promise_sent('F', 'Revised forecast', "I'll send the forecast by Friday.")])
        board = os.path.join(d, 'board.json')
        with open(board, 'w') as f:
            json.dump({'must': [], 'commitments': {'mine': [{'who': 'Dana', 'what': 'Send the forecast to Dana', 'cid': 'F', 'due': 'Nov 6, 2026 (Fri)'}], 'others': []}}, f)
        env = dict(os.environ, TRIAGE_MAIL_GLOB=os.path.join(d, 'OUTLOOK_LIST_MESSAGES_*.json'), BOARD_GATE_BOARD=board,
                   BOARD_GATE_CLASSIFIED=os.path.join(d, 'none.json'))
        proc = subprocess.run([sys.executable, os.path.join(SCRIPTS, 'board_gate.py')], capture_output=True, text=True, env=env)
        self.assertEqual(proc.returncode, 0, proc.stdout)
        with open(board) as f:
            rows = json.load(f)['excluded']
        self.assertEqual([(r['subject'], r['code']) for r in rows], [('Revised forecast', 'COMMIT')])


class CliTests(unittest.TestCase):
    def run_cli(self, d, board=None, classified=None, messages=None):
        mail_file(d, 'OUTLOOK_LIST_MESSAGES_a.json', messages if messages is not None else [
            inbound('A', '2026-11-04T10:00:00Z', subject='Audit evidence'), inbound('B', '2026-11-04T09:00:00Z', subject='Newsletter')])
        env = dict(os.environ, TRIAGE_MAIL_GLOB=os.path.join(d, 'OUTLOOK_LIST_MESSAGES_*.json'),
                   BOARD_GATE_BOARD=os.path.join(d, 'board.json'), BOARD_GATE_CLASSIFIED=os.path.join(d, 'classified.json'))
        if board is not None:
            with open(os.path.join(d, 'board.json'), 'w') as fh:
                json.dump(board, fh)
        if classified is not None:
            with open(os.path.join(d, 'classified.json'), 'w') as fh:
                json.dump(classified, fh)
        return subprocess.run([sys.executable, '-I', os.path.join(SCRIPTS, 'board_gate.py')], capture_output=True, text=True, env=env)

    def test_missing_rows_exit_1_and_list_them(self):
        with tempfile.TemporaryDirectory() as d:
            proc = self.run_cli(d, board={'must': [{'cid': 'A'}]})
        self.assertEqual(proc.returncode, 1)
        self.assertIn('missing 1 of 2 rows', proc.stdout)
        self.assertIn('I2|Newsletter', proc.stdout)

    def test_all_accounted_exit_0(self):
        with tempfile.TemporaryDirectory() as d:
            proc = self.run_cli(d, board={'must': [{'cid': 'A'}]}, classified={'I2': 'INFO: newsletter, no ask'})
        self.assertEqual(proc.returncode, 0, proc.stdout)
        self.assertEqual(proc.stdout.strip(), 'ok 2 of 2 rows accounted, calendar 0 events from 0 files in no folder, promises none')

    def test_no_board_exits_2(self):
        with tempfile.TemporaryDirectory() as d:
            proc = self.run_cli(d)
        self.assertEqual(proc.returncode, 2)
        self.assertIn('board.json', proc.stdout)

    def test_no_saved_mail_exits_0(self):
        with tempfile.TemporaryDirectory() as d:
            env = dict(os.environ, TRIAGE_MAIL_GLOB=os.path.join(d, 'none_*.json'), BOARD_GATE_BOARD=os.path.join(d, 'board.json'))
            with open(os.path.join(d, 'board.json'), 'w') as fh:
                json.dump({}, fh)
            proc = subprocess.run([sys.executable, '-I', os.path.join(SCRIPTS, 'board_gate.py')], capture_output=True, text=True, env=env)
        self.assertEqual(proc.returncode, 0)
        self.assertEqual(proc.stdout.strip(), 'ok no saved mail')


class ExcludedTests(unittest.TestCase):
    def msg(self, cid, when, subject, link=None, **kw):
        m = inbound(cid, when, subject=subject, **kw)
        if link:
            m['webLink'] = link
        return m

    def rows(self):
        return t.triage([self.msg('A', '2026-11-04T10:00:00Z', 'Audit evidence', 'https://o.example/a'),
                         self.msg('B', '2026-11-04T09:00:00Z', 'Newsletter', 'https://o.example/b', sender='news@x.com')])

    def test_a_row_without_a_card_lists_subject_sender_reason_and_link(self):
        out = g.excluded(self.rows(), {'A'}, {'I2': 'INFO: newsletter, no ask here'})
        self.assertEqual(out, [{'subject': 'Newsletter', 'from': 'news@x.com', 'code': 'INFO', 'reason': 'newsletter, no ask here', 'link': 'https://o.example/b'}])

    def test_rows_with_a_card_are_not_listed(self):
        self.assertEqual(g.excluded(self.rows(), {'A', 'B'}, {}), [])

    def test_ignored_mail_is_listed_as_ignored_earlier(self):
        res = t.triage([self.msg('A', '2026-11-04T10:00:00Z', 'Old ask', cats=['Brief: Ignored'])])
        out = g.excluded(res, set(), {})
        self.assertEqual((out[0]['code'], out[0]['reason']), ('IGNORED', 'Ignored earlier'))

    def test_automated_mail_needs_no_written_reason(self):
        res = t.triage([self.msg('A', '2026-11-04T10:00:00Z', 'Build failed', sender='no-reply@x.com')])
        out = g.excluded(res, set(), {})
        self.assertEqual((out[0]['code'], out[0]['reason']), ('AUTO', 'Automated mail'))

    def test_a_sent_row_without_a_card_is_listed_with_its_recipients(self):
        res = t.triage([sent('S', '2026-11-04T10:00:00Z', to=('b@x.com', 'c@x.com'), subject='Quote')])
        out = g.excluded(res, set(), {'W1': 'REPLIED: answered on the phone already'})
        self.assertEqual((out[0]['subject'], out[0]['from'], out[0]['code']), ('Quote', 'b@x.com, c@x.com', 'REPLIED'))

    def test_a_link_that_is_not_https_is_dropped(self):
        res = t.triage([self.msg('A', '2026-11-04T10:00:00Z', 'Odd', 'javascript:alert(1)')])
        self.assertEqual(g.excluded(res, set(), {'I1': 'INFO: nothing to do about it'})[0]['link'], '')

    def test_gate_writes_the_list_into_board_json_when_it_passes(self):
        with tempfile.TemporaryDirectory() as d:
            proc = CliTests().run_cli(d, board={'must': [{'cid': 'A'}]}, classified={'I2': 'INFO: newsletter, no ask here'})
            with open(os.path.join(d, 'board.json')) as fh:
                board = json.load(fh)
        self.assertEqual(proc.returncode, 0, proc.stdout)
        self.assertEqual([x['subject'] for x in board['excluded']], ['Newsletter'])
        self.assertEqual(board['must'], [{'cid': 'A'}])


class FillNamesTests(unittest.TestCase):
    def test_an_address_on_a_card_becomes_the_name(self):
        a = inbound('A', '2026-11-04T10:00:00Z', sender='alice.morgan@x.com')
        a['from']['emailAddress']['name'] = 'Alice Morgan (Manager)'
        board = {'waiting': [{'subject': 'S', 'recipients': 'alice.morgan.test@y.com, bob.singh@y.com',
                              'responses': 'Replied: none. Waiting: alice.morgan.test@y.com, bob.singh@y.com.'}]}
        g.fill_names(result_of(a), board)
        self.assertEqual(board['waiting'][0]['recipients'], 'Alice Morgan, Bob Singh')
        self.assertEqual(board['waiting'][0]['responses'], 'Replied: none. Waiting: Alice Morgan, Bob Singh.')
        self.assertEqual(g.address_name_gaps(board), [])

    def test_an_address_that_holds_no_name_is_still_refused(self):
        board = {'must': [{'subject': 'S', 'person': 'info@x.com'}]}
        g.fill_names(two_rows(), board)
        self.assertEqual(len(g.address_name_gaps(board)), 1)


if __name__ == '__main__':
    unittest.main()


Q1_BODY = ("Hi Kishan,\nHope the week is going well. We spent most of yesterday's leadership meeting on the hiring freeze, the new office lease "
           "and how the budget moves into Q1. A lot of that is still open and I will share the notes once they are final.\n"
           "One thing I do need from you: please send me your team's Q1 hiring plan by Friday EOD.\nCarol")


class FullTextGateTests(unittest.TestCase):
    """A cut-off preview hides the ask. The full text in bodies.json is checked for asks, so INFO on it is refused."""

    def rows(self, bodies=None):
        m = promise_in('Q1', 'Q1 hiring plan', Q1_BODY[:255])
        return t.triage([m], bodies=bodies)['conversations']

    def test_without_the_full_text_the_ask_is_hidden_and_info_needs_the_text(self):
        row = self.rows()[0]
        self.assertTrue(row['previewCut'])
        self.assertFalse(row['asks'])
        self.assertIn('bodies.json', g.code_problem(row, 'INFO: read in full, leadership update only'))

    def test_with_the_full_text_info_is_refused_because_it_asks(self):
        row = self.rows({'I1': Q1_BODY})[0]
        self.assertTrue(row['readFull'] and row['asks'])
        self.assertEqual(g.code_problem(dict(row, sentAfter=False), 'INFO: leadership update only'), g.INBOUND_ASK_NOTE)

    def test_the_preview_saved_as_the_full_text_does_not_count(self):
        for copy in (Q1_BODY[:255], '<p>' + Q1_BODY[:255].replace('\n', '<br>') + '</p>', Q1_BODY[:120]):
            row = self.rows({'I1': copy})[0]
            self.assertFalse(row['readFull'])
            self.assertIn('bodies.json', g.code_problem(row, 'INFO: read in full, leadership update only'))

    def test_the_cid_also_works_as_the_key(self):
        row = self.rows({'Q1': Q1_BODY})[0]
        self.assertTrue(row['readFull'] and row['asks'])


class ResponsesGateTests(unittest.TestCase):
    def test_a_waiting_card_without_responses_is_a_gap(self):
        board = {'waiting': [{'subject': 'Vendor quote', 'responses': 'Replied: none. Waiting: Vendor Sales.'}, {'subject': 'Offsite agenda'},
                             {'subject': 'Roadmap', 'responses': '  '}]}
        self.assertEqual([s for _, s in g.responses_gaps(board)],
                         ['Offsite agenda (no responses, write who replied and who is still waiting)',
                          'Roadmap (no responses, write who replied and who is still waiting)'])
        self.assertEqual(g.responses_gaps({'waiting': [], 'must': [{'subject': 'x'}]}), [])


class DupSenderTests(unittest.TestCase):
    def test_dup_from_a_different_sender_is_refused(self):
        a = inbound('A', '2026-11-04T10:00:00Z', subject='Travel approval', sender='alice@x.com')
        c = inbound('C', '2026-11-04T09:00:00Z', subject='Travel approval', sender='carol@x.com')
        res = result_of(a, c)
        gaps = g.missing(res, {'A'}, {'I2': 'DUP: same travel approval ask as the newer mail'})
        self.assertEqual(len(gaps), 1)
        self.assertIn('same sender', gaps[0][1])

    def test_dup_from_the_same_sender_passes(self):
        a = inbound('A', '2026-11-04T10:00:00Z', subject='Travel approval', sender='alice@x.com')
        b = inbound('B', '2026-11-04T09:00:00Z', subject='Travel approval', sender='alice@x.com')
        self.assertEqual(g.missing(result_of(a, b), {'A'}, {'I2': 'DUP: same travel approval ask as the newer mail'}), [])


class DueNowTests(unittest.TestCase):
    def board(self):
        return {'asOf': 'Dec 2, 2026', 'waitingYou': [dict(subject='today', due='Dec 2, 2026 (Wed)'), dict(subject='later', due='Dec 4, 2026 (Fri)'),
                                                                    dict(subject='late', due='Nov 30, 2026 (Mon), passed'), dict(subject='none', due='No due date')]}

    def test_due_today_or_overdue_in_waiting_you_is_a_gap(self):
        self.assertEqual([s.split(' (')[0] for _, s in g.due_now_gaps(self.board())], ['today', 'late'])

    def test_no_as_of_is_not_checked(self):
        b = self.board(); del b['asOf']
        self.assertEqual(g.due_now_gaps(b), [])


Q1_PROMISE = 'A lot of that is still open and I will share the notes once they are final.'


class NoPromiseExcuseTests(unittest.TestCase):
    def test_a_waiting_promise_cannot_be_called_no_promise_even_on_a_carded_line(self):
        res = result_of(promise_in('Q', 'Q1 hiring plan', Q1_PROMISE))
        gaps = g.commitment_gaps(res, {'commitments': {'mine': [], 'others': []}}, {'I1': 'NOPROMISE: conditional notes offer, once they are final'})
        self.assertEqual(len(gaps), 1)
        self.assertIn('still a promise', gaps[0][1])

    def test_a_promise_to_someone_else_or_a_false_positive_stays_clearable(self):
        res = result_of(promise_in('D', 'Contract delivery to Dana', "Dana, I'll send you the signed contract on Friday."))
        self.assertEqual(g.commitment_gaps(res, {}, {'I1': 'NOPROMISE: promise is made to Dana, not to you'}), [])


class DueGapTests(unittest.TestCase):
    def setUp(self):
        po = promise_in('P', 'Please approve PO 4471', 'Hi Kishan, details are in the attached sheet. Bob')
        cs = promise_in('C', 'Contract countersignature', 'Hi Kishan, the Northwind contract needs your countersignature before Friday. Bob', when='2026-11-04T08:00:00Z')
        self.res = result_of(po, cs)

    def test_an_invented_date_and_a_dropped_date_are_both_gaps(self):
        board = {'waitingYou': [{'cid': 'P', 'subject': 'Please approve PO 4471', 'due': 'Dec 4, 2026 (Fri)'},
                                {'cid': 'C', 'subject': 'Contract countersignature', 'due': 'No due date'}]}
        notes = [s for _, s in g.due_gaps(self.res, board)]
        self.assertEqual(len(notes), 2)
        self.assertIn('names no date', notes[0])
        self.assertIn('names a due date', notes[1])

    def test_grounded_dues_and_tied_dues_pass(self):
        board = {'waitingYou': [{'cid': 'P', 'subject': 'Please approve PO 4471', 'due': 'No due date'},
                                {'cid': 'C', 'subject': 'Contract countersignature', 'due': 'No due date (tied to: before Friday)'}]}
        self.assertEqual(g.due_gaps(self.res, board), [])

    def test_a_commitment_row_follows_its_promise_sentence(self):
        res = result_of(promise_in('Q', 'Q1 hiring plan', Q1_PROMISE))
        bad = {'commitments': {'others': [{'cid': 'Q', 'what': 'Share the notes', 'due': 'Dec 4, 2026 (Fri)'}]}}
        good = {'commitments': {'others': [{'cid': 'Q', 'what': 'Share the notes', 'due': 'No due date (tied to: once they are final)'}]}}
        self.assertEqual(len(g.due_gaps(res, bad)), 1)
        self.assertEqual(g.due_gaps(res, good), [])



class MeetingGateTests(unittest.TestCase):
    def setUp(self):
        d = tempfile.mkdtemp()
        self.events, _ = t.load_events([calendar_file(d)])
        mails = [promise_in('C', 'Client call deck', 'Hi Kishan, can you finish the pricing deck before the client call? Dana', when='2026-12-02T09:00:00Z'),
                 promise_in('D', 'Design review mockups', 'Hi Kishan, please send me the mockups ahead of the design review. Bob', when='2026-12-02T08:00:00Z'),
                 promise_in('V', 'Vendor review summary', 'Hi Kishan, please send me the summary before the vendor review. Bob', when='2026-12-02T07:00:00Z')]
        self.res = result_of(*mails)

    def board(self, dues):
        return {'waitingYou': [{'cid': cid, 'subject': cid, 'due': due} for cid, due in dues.items()]}

    def test_wrong_meeting_dues_are_gaps(self):
        gaps = g.meeting_due_gaps(self.res, self.board({'C': 'Meeting not found', 'D': 'Dec 3, 2026 (Thu)', 'V': 'Dec 4, 2026 (Fri)'}), self.events)
        notes = ' '.join(n for _, n in gaps)
        self.assertEqual(len(gaps), 3)
        self.assertIn('use its start as the due', notes)
        self.assertIn('write Several meetings match', notes)
        self.assertIn('write Meeting not found', notes)

    def test_calendar_dues_pass(self):
        board = self.board({'C': 'Dec 3, 2026 (Thu) 10:00, passed', 'D': 'Several meetings match', 'V': 'Meeting not found'})
        self.assertEqual(g.meeting_due_gaps(self.res, board, self.events), [])
        self.assertEqual(g.meeting_due_gaps(self.res, self.board({'C': 'Meeting not found'}), []), [])

    def test_meeting_lines_add_alerts_board_items_and_promises_once(self):
        board = {'waitingYou': [{'person': 'Dana Whitfield (VP)', 'subject': 'Client call deck', 'due': 'Dec 3, 2026 (Thu)'},
                                {'person': 'Bob Singh', 'subject': 'Design review mockups', 'due': 'Several meetings match'}],
                 'commitments': {'mine': [{'who': 'Dana Whitfield', 'what': 'Send the revised forecast to Dana', 'due': 'Dec 4, 2026 (Fri)'}]},
                 'meetings': {'entries': ["\nI'm checking the signed-in mailbox for the 14-day window.\nClient call (VIP) | Dec 3, 2026 10:00 to 11:00\nHigh confidence thread: pricing deck pending\nNo decisions, alerts, board links, or promises are present.",
                                          'The meeting has no attendees, so no high-confidence links apply.\nInternal sync\nDec 3, 2026, 10:00 to 11:00\nLow confidence: Client call\nLink: https://o.example/x',
                                          'Design review, Dec 3, 2026 14:00 to 15:00\nNo related email found'],
                              'unsummarized': ['Design review - mobile, Dec 4, 2026 11:00 to 12:00', 'Offsite day, Dec 7, 2026', 'Vendor lunch, Dec 4, 2026 12:00 to 13:00']}}
        g.meeting_lines(board, self.events)
        g.meeting_lines(board, self.events)
        client, sync, design = board['meetings']['entries']
        self.assertTrue(client.startswith('Client call (VIP), Dec 3 10:00 to 11:00\n'))
        self.assertNotIn("I'm checking", client)
        self.assertNotIn('No decisions', client)
        self.assertTrue(sync.startswith('Internal sync, Dec 3 10:00 to 11:00\n'))
        self.assertTrue(sync.endswith('Link: https://o.example/x'))
        self.assertEqual(board['meetings']['unsummarized'], ['Design review - mobile, Dec 4 11:00 to 12:00', 'Offsite day, Dec 7 all day', 'Vendor lunch, Dec 4, 2026 12:00 to 13:00'])
        self.assertIn('Alert: overlaps Internal sync (10:00 to 11:00)', client)
        self.assertIn('Alert: back to back with Project Falcon kickoff', client)
        self.assertIn('On the board: Client call deck (Dana Whitfield (VP)), due Dec 3, 2026 (Thu)', client)
        self.assertIn('Your promise: Send the revised forecast to Dana, due Dec 4, 2026 (Fri)', client)
        self.assertEqual(client.count('Alert: overlaps'), 1)
        self.assertIn('Alert: nothing to prep, no related mail or open item', sync)
        self.assertIn('On the board: Design review mockups', design)
        self.assertTrue(design.startswith('Design review, Dec 3 14:00 to 15:00\nNo related email found'))


class MeetingRankTests(unittest.TestCase):
    def test_subject_matches_rank_before_attendee_matches_and_notes_are_dropped(self):
        d = tempfile.mkdtemp()
        events, _ = t.load_events([calendar_file(d)])
        board = {'waitingYou': [{'person': 'Bob Singh', 'subject': 'Team sync', 'due': 'Dec 2'},
                                {'person': 'Alice Morgan', 'subject': 'Falcon kickoff agenda', 'due': 'No due date'}],
                 'meetings': {'entries': ['\nThe mailbox shows one thread. I\u2019m reading it now.\nProject Falcon kickoff | Dec 3, 2026 09:00 to 10:00\n'
                                          'The profile is Kishan Gajipara, and Sent Items returned one page.\nHigh: agenda ready, no open items.'], 'unsummarized': []}}
        g.meeting_lines(board, events)
        entry = board['meetings']['entries'][0]
        self.assertNotIn('\u2019m reading', entry)
        self.assertNotIn('The profile is', entry)
        self.assertIn('High: agenda ready', entry)
        self.assertLess(entry.index('Falcon kickoff agenda'), entry.index('Team sync'))


class MeetingShapeTests(unittest.TestCase):
    def test_a_pipe_separated_heading_with_a_vip_prefix_is_rebuilt_from_the_calendar(self):
        d = tempfile.mkdtemp()
        events, _ = t.load_events([calendar_file(d)])
        board = {'waitingYou': [{'person': 'Dana Whitfield (VP)', 'subject': 'Client call deck', 'due': 'Dec 3'}],
                 'meetings': {'entries': ['VIP | Client call | Thursday, Dec 3\n10:00 AM to 11:00 AM\nHigh: Client call\nInvite is in place.'], 'unsummarized': []}}
        g.meeting_lines(board, events)
        entry = board['meetings']['entries'][0]
        self.assertTrue(entry.startswith('Client call (VIP), Dec 3 10:00 to 11:00\nHigh: Client call'), entry)
        self.assertIn('On the board: Client call deck', entry)
        self.assertNotIn('Thursday', entry)

    def test_vip_prefix_and_split_date_lines_are_understood(self):
        d = tempfile.mkdtemp()
        events, _ = t.load_events([calendar_file(d)])
        board = {'waitingYou': [{'person': 'Dana Whitfield (VP)', 'subject': 'Client call deck', 'due': 'Dec 3'}],
                 'meetings': {'entries': ['VIP: Client call\nDecember 3, 2026\n10:00 AM to 11:00 AM\nHigh: Client call\nInvite is in place.',
                                          'Project Falcon kickoff (VIP)\nDec 3, 2026, 9:00 AM to 10:00 AM\nNo related email found',
                                          'Internal sync\nClient call, low confidence: Teams invite sent to Dana.\nProject Falcon kickoff, low confidence: Teams invite.'],
                              'unsummarized': []}}
        g.meeting_lines(board, events)
        client, falcon, sync = board['meetings']['entries']
        self.assertTrue(client.startswith('Client call (VIP), Dec 3 10:00 to 11:00\nHigh: Client call\nInvite is in place.'))
        self.assertIn('Alert: overlaps Internal sync (10:00 to 11:00)', client)
        self.assertIn('On the board: Client call deck', client)
        self.assertNotIn('December 3, 2026', client)
        self.assertTrue(falcon.startswith('Project Falcon kickoff (VIP), Dec 3 09:00 to 10:00\nNo related email found'))
        self.assertNotIn('9:00 AM to 10:00 AM', falcon)
        self.assertIn('Alert: nothing to prep, no related mail or open item', sync)


class VerdictTests(unittest.TestCase):
    def run_gate(self, classified):
        d = tempfile.mkdtemp()
        mail_file(d, 'OUTLOOK_LIST_MESSAGES_1.json', [inbound('A', '2026-11-04T10:00:00Z', subject='Audit evidence')])
        board, cls = os.path.join(d, 'board.json'), os.path.join(d, 'classified.json')
        with open(board, 'w') as f:
            json.dump({'must': []}, f)
        with open(cls, 'w') as f:
            json.dump(classified, f)
        env = dict(os.environ, TRIAGE_MAIL_GLOB=os.path.join(d, 'OUTLOOK_LIST_MESSAGES_*.json'), BOARD_GATE_BOARD=board, BOARD_GATE_CLASSIFIED=cls,
                   TRIAGE_CAL_GLOBS=os.path.join(d, 'none_*.json'))
        proc = subprocess.run([sys.executable, os.path.join(SCRIPTS, 'board_gate.py')], capture_output=True, text=True, env=env)
        with open(board) as f:
            return proc.returncode, json.load(f)

    def test_a_refusal_marks_the_board_refused_with_its_text(self):
        code, board = self.run_gate({})
        self.assertEqual((code, board['gate']), (1, 'refused'))
        self.assertIn('missing 1 of 1 rows', board['gateRefusal'])

    def test_a_pass_marks_the_board_ok_and_drops_an_old_refusal(self):
        code, board = self.run_gate({'I1': 'INFO: audit status note, nothing asked'})
        self.assertEqual((code, board['gate']), (0, 'ok'))
        self.assertNotIn('gateRefusal', board)


class LastChanceTests(unittest.TestCase):
    def run_gate(self, d, board, classified):
        with open(os.path.join(d, 'board.json'), 'w') as f:
            json.dump(board, f)
        with open(os.path.join(d, 'classified.json'), 'w') as f:
            json.dump(classified, f)
        env = dict(os.environ, TRIAGE_MAIL_GLOB=os.path.join(d, 'OUTLOOK_LIST_MESSAGES_*.json'), BOARD_GATE_BOARD=os.path.join(d, 'board.json'),
                   BOARD_GATE_CLASSIFIED=os.path.join(d, 'classified.json'), TRIAGE_CAL_GLOBS=os.path.join(d, 'none_*.json'))
        proc = subprocess.run([sys.executable, os.path.join(SCRIPTS, 'board_gate.py')], capture_output=True, text=True, env=env)
        with open(os.path.join(d, 'board.json')) as f:
            return proc.returncode, proc.stdout, json.load(f)

    def test_the_fourth_check_leaves_out_the_rows_it_cannot_pass_and_says_ok(self):
        d = tempfile.mkdtemp()
        mail_file(d, 'OUTLOOK_LIST_MESSAGES_1.json', [inbound('A', '2026-11-04T10:00:00Z', subject='Audit evidence'),
                                                     inbound('B', '2026-11-04T11:00:00Z', subject='Lunch menu')])
        board = {'must': [{'cid': 'A', 'subject': 'Audit evidence', 'person': 'a@x.com', 'due': 'No due date'}]}
        classified = {'I1': 'INFO: lunch menu, nothing asked'}  # newest first, Lunch menu is I1
        for _ in range(3):
            code, out, saved = self.run_gate(d, board, classified)
            self.assertEqual((code, saved['gate']), (1, 'refused'), out)
        code, out, saved = self.run_gate(d, board, classified)
        self.assertEqual((code, saved['gate']), (0, 'ok'), out)
        self.assertEqual(saved['must'], [])
        left = [r for r in saved['excluded'] if r['subject'] == 'Audit evidence']
        self.assertEqual(len(left), 1)
        self.assertEqual(left[0]['code'], 'CHECK')
        self.assertIn('the name is an email address', left[0]['reason'])
        self.assertIn('left out 1 rows the check could not pass', out)
        with open(os.path.join(d, 'board.json')) as f:
            again = json.load(f)
        code, out, saved = self.run_gate(d, again, classified)
        self.assertEqual((code, saved['gate']), (0, 'ok'), out)
        self.assertEqual([r['subject'] for r in saved['excluded'] if r['code'] == 'CHECK'], ['Audit evidence'])

    def test_refusals_of_an_earlier_run_do_not_count(self):
        d = tempfile.mkdtemp()
        mail_file(d, 'OUTLOOK_LIST_MESSAGES_1.json', [inbound('A', '2026-11-04T10:00:00Z', subject='Audit evidence')])
        bad = {'must': [{'cid': 'A', 'subject': 'Audit evidence', 'person': 'a@x.com', 'due': 'No due date'}]}
        for _ in range(3):
            self.run_gate(d, bad, {})
        os.remove(os.path.join(d, 'OUTLOOK_LIST_MESSAGES_1.json'))
        mail_file(d, 'OUTLOOK_LIST_MESSAGES_2.json', [inbound('A', '2026-11-04T10:00:00Z', subject='Audit evidence')])
        code, _, saved = self.run_gate(d, bad, {})
        self.assertEqual((code, saved['gate']), (1, 'refused'))

    def test_a_row_is_left_out_only_after_its_own_three_refusals(self):
        d = tempfile.mkdtemp()
        mail_file(d, 'OUTLOOK_LIST_MESSAGES_1.json', [inbound('A', '2026-11-04T10:00:00Z', subject='Lunch menu'),
                                                     inbound('B', '2026-11-04T11:00:00Z', subject='Audit evidence')])
        board = {'must': [{'cid': 'B', 'subject': 'Audit evidence', 'person': 'b@x.com', 'due': 'No due date'}]}
        for _ in range(3):
            code, out, _ = self.run_gate(d, board, {})
            self.assertIn('missing 1 of 2 rows', out)
        code, out, saved = self.run_gate(d, board, {})
        self.assertEqual((code, saved['gate']), (1, 'refused'), out)
        self.assertIn('names need work', out)
        for _ in range(2):
            self.assertEqual(self.run_gate(d, board, {})[0], 1)
        code, out, saved = self.run_gate(d, board, {})
        self.assertEqual((code, saved['gate']), (0, 'ok'), out)
        self.assertEqual(sorted(r['subject'] for r in saved['excluded'] if r['code'] == 'CHECK'), ['Audit evidence', 'Lunch menu'])

    def test_a_pass_resets_the_count(self):
        d = tempfile.mkdtemp()
        mail_file(d, 'OUTLOOK_LIST_MESSAGES_1.json', [inbound('A', '2026-11-04T10:00:00Z', subject='Audit evidence')])
        bad = {'must': [{'cid': 'A', 'subject': 'Audit evidence', 'person': 'a@x.com', 'due': 'No due date'}]}
        good = {'must': [{'cid': 'A', 'subject': 'Audit evidence', 'person': 'Ann Lee', 'due': 'No due date'}]}
        for _ in range(3):
            self.run_gate(d, bad, {})
        self.assertEqual(self.run_gate(d, good, {})[0], 0)
        code, _, saved = self.run_gate(d, bad, {})
        self.assertEqual((code, saved['gate']), (1, 'refused'))


class AckReplyTests(unittest.TestCase):
    def rows(self, reply):
        req = promise_sent('D', 'Delivery confirmation request [E21-01]', 'Can you confirm the delivery date?', when='2026-11-04T09:00:00Z')
        rep = promise_in('D', 'Re: Delivery confirmation request [E21-01]', reply, when='2026-11-04T11:00:00Z')
        return result_of(req, rep)

    def test_an_acknowledgement_does_not_close_a_sent_request(self):
        res = self.rows("Received, I'll look at it. On it, will check.\nAlice")
        w = res['awaiting'][0]
        self.assertTrue(w['repliesAfter'][0]['ack'])
        self.assertIn('Waiting on others card', g.code_problem(w, 'REPLIED: Alice replied to the request'))
        self.assertEqual(g.code_problem(w, 'INFO: Alice acknowledged the request'), g.SENT_ASK_NOTE)

    def test_an_answer_closes_it(self):
        w = self.rows('Delivery is next Tuesday.\nAlice')['awaiting'][0]
        self.assertFalse(w['repliesAfter'][0]['ack'])
        self.assertEqual(g.code_problem(w, 'REPLIED: delivery date answered by Alice'), '')

    def test_a_sent_row_is_in_commitments_only_for_its_own_promise(self):
        res = self.rows("Received, I'll look at it. On it, will check.\nAlice")
        board = {'commitments': {'others': [{'cid': 'D', 'who': 'Alice Morgan', 'what': 'Look at the delivery date'}], 'mine': []}}
        rows = g.excluded(res, set(), {'W1': 'INFO: placeholder reason here'}, g.promise_cids(res, board))
        self.assertNotIn('COMMIT', [r['code'] for r in rows if r['subject'].startswith('Delivery confirmation')])


class MeetingDateConflictTests(unittest.TestCase):
    def test_a_meeting_date_is_not_called_invented(self):
        d = tempfile.mkdtemp()
        events, _ = t.load_events([calendar_file(d)])
        res = result_of(promise_in('C', 'Client call deck', 'Hi Kishan, can you finish the pricing deck before the client call? Dana'))
        board = {'waitingYou': [{'cid': 'C', 'subject': 'Client call deck', 'due': 'Dec 3, 2026 (Thu), 10:00 AM'}]}
        self.assertEqual(g.due_gaps(res, board), [])
        self.assertEqual(g.meeting_due_gaps(res, board, events), [])


class InviteLinkTests(unittest.TestCase):
    def test_low_confidence_links_to_other_meeting_invites_are_dropped(self):
        d = tempfile.mkdtemp()
        events, _ = t.load_events([calendar_file(d)])
        board = {'meetings': {'entries': ['Internal sync\nLow confidence, Client call: Teams invite sent to Dana. No decisions stated.\n'
                                          'Low confidence | Project Falcon kickoff\nTeams kickoff invite is in place for Alice and Bob.\nHigh: budget numbers thread open'],
                              'unsummarized': []}}
        g.meeting_lines(board, events)
        entry = board['meetings']['entries'][0]
        self.assertNotIn('Client call', entry.split('Alert')[0])
        self.assertNotIn('Teams kickoff invite', entry)
        self.assertIn('High: budget numbers thread open', entry)


class FullNameLinkTests(unittest.TestCase):
    def test_a_first_name_alone_never_links_but_an_address_or_full_name_does(self):
        self.assertFalse(g.full_name_in('Alice', ['alice.morgan.test@mail.example']))
        self.assertTrue(g.full_name_in('Alice Morgan (VP)', ['alice.morgan.test@mail.example']))
        self.assertFalse(g.full_name_in('Alice Chen', ['alice.morgan.test@mail.example']))
        ev = {'title': 'Weekly sync', 'attendees': ['ravi.shah@corp.com']}
        board = {'waitingYou': [{'cid': 'R', 'person': 'Ravi', 'subject': 'Numbers'}]}
        self.assertEqual(len(g.related_cards(board, ev, {'R': {'ravi.shah@corp.com'}})), 1)
        self.assertEqual(g.related_cards(board, ev, {}), [])


class RowLabelTests(unittest.TestCase):
    def test_a_left_out_reason_never_shows_a_table_row_label(self):
        self.assertEqual(g.ROW_LABEL.sub('', 'end-of-day omits I57 actionable thread'), 'end-of-day omits  actionable thread')
        self.assertEqual(g.ROW_LABEL.sub('', 'see W12 and I3'), 'see  and ')
        self.assertEqual(g.ROW_LABEL.sub('', 'PO 4471 for IT'), 'PO 4471 for IT')


class PrepLineTests(unittest.TestCase):
    def test_working_notes_and_citation_tags_never_reach_the_brief(self):
        self.assertEqual(g.prep_line('- The mailbox search found a vendor thread. I\u2019m completing inbox pagination before deciding.'), '')
        self.assertEqual(g.prep_line('After excluding bulk mail, the three strongest matches are quotes.'), '')
        self.assertEqual(g.prep_line('- <cite>citation_0</cite>'), '')
        self.assertEqual(g.prep_line('Medium confidence: Vendor scorecard <cite>citation_1</cite>'), 'Medium confidence: Vendor scorecard')
        self.assertEqual(g.prep_line('On the board: Budget sync numbers'), '')
        self.assertEqual(g.prep_line('High: Budget sync invitation'), 'High: Budget sync invitation')
        self.assertEqual(g.prep_line('The mailbox search returned one inbox continuation page. I\u2019m exhausting the inbox page before selecting threads.'), '')
        self.assertEqual(g.prep_line('The inbox has more than one page, so I\u2019m continuing the required pagination before matching threads.'), '')
        self.assertEqual(g.prep_line('Open: Attendance decision not available.'), 'Open: Attendance decision not available.')


class AutomaticReplyTests(unittest.TestCase):
    def test_an_out_of_office_or_bounce_never_answers_a_sent_request(self):
        row = {'cid': 'W', 'subject': 'Delivery confirmation request', 'to': ['a@x.com'], 'asks': True,
               'repliesAfter': [{'from': 'a@x.com', 'received': '2026-12-03T11:00:00Z', 'ack': False, 'auto': True}]}
        self.assertEqual(g.code_problem(row, 'INFO: delivery failure leaves no live response path'), g.SENT_ASK_NOTE)
        self.assertIn('acknowledge', g.code_problem(row, 'REPLIED: answered'))
        row['repliesAfter'].append({'from': 'a@x.com', 'received': '2026-12-03T12:00:00Z', 'ack': False, 'auto': False})
        self.assertEqual(g.code_problem(row, 'REPLIED: Alice confirmed the date'), '')


class AutomatedReplyCardTests(unittest.TestCase):
    def test_a_waiting_card_is_not_noise_when_its_thread_holds_an_automatic_reply(self):
        result = {'conversations': [{'cid': 'C1', 'subject': 'Automatic reply: Delivery confirmation', 'from': 'a@x.com', 'auto': True},
                              {'cid': 'C2', 'subject': 'Weekly newsletter', 'from': 'news@x.com', 'auto': True}],
                  'awaiting': [{'cid': 'C1', 'subject': 'Delivery confirmation', 'to': ['a@x.com']}]}
        self.assertEqual(g.automated_cards(result, {'C1'}), [])
        self.assertEqual([s for _, s in g.automated_cards(result, {'C1', 'C2'})], ['Weekly newsletter'])


class OneCardPerConversationTests(unittest.TestCase):
    def test_two_cards_for_one_conversation_are_named(self):
        board = {'waiting': [{'cid': 'C1', 'subject': 'Re: Q1 vendor review'}, {'cid': 'C1', 'subject': 'Q1 vendor review'},
                             {'cid': 'C2', 'subject': 'Vendor quote'}],
                 'waitingYou': [{'cid': 'C3', 'subject': 'Contract'}], 'must': [{'cid': 'C3', 'subject': 'Contract'}]}
        self.assertEqual(sorted(g.duplicate_cards(board)), [('C1', 'Re: Q1 vendor review | Q1 vendor review'), ('C3', 'Contract | Contract')])
        self.assertEqual(g.duplicate_cards({'waiting': [{'cid': 'C2', 'subject': 'Vendor quote'}]}), [])


class KeptPromiseTests(unittest.TestCase):
    def test_kept_needs_a_later_message_from_the_person_who_promised(self):
        result = {'conversations': [{'cid': 'G', 'subject': 'Q1 vendor review', 'promises': ['Yes, I will.'], 'openPromises': 1}], 'awaiting': []}
        gaps = g.commitment_gaps(result, {'waiting': [{'cid': 'G'}]}, {'I1': 'KEPT: covered by the waiting card'})
        self.assertEqual(len(gaps), 1)
        self.assertIn('later message', gaps[0][1])
        result['conversations'][0]['openPromises'] = 0
        self.assertEqual(g.commitment_gaps(result, {'waiting': [{'cid': 'G'}]}, {'I1': 'KEPT: Kishan sent the costs later'}), [])

    def test_the_ok_line_lists_inbound_promise_lines_and_their_codes(self):
        result = {'conversations': [{'cid': 'G', 'subject': 'S', 'promises': ['Yes, I will.']}, {'cid': 'H', 'subject': 'T', 'promises': []}], 'awaiting': []}
        self.assertEqual(g.promise_summary(result, {'I1': 'KEPT: done'}), 'promises I1 KEPT')
        self.assertEqual(g.promise_summary(result, {}), 'promises I1 row')


class AckNotRepliedTests(unittest.TestCase):
    def test_a_card_may_not_call_an_acknowledgement_a_reply(self):
        result = {'conversations': [], 'awaiting': [{'cid': 'G', 'subject': 'Q1 vendor review', 'to': ['k@gmail.com', 'sam@mail.example', 'n@corp.com'],
                  'names': {'sam@mail.example': 'Sam Lee', 'n@corp.com': 'Priya Shah'},
                  'repliesAfter': [{'from': 'sam@mail.example', 'ack': True}, {'from': 'n@corp.com', 'ack': True}]}]}
        bad = {'waiting': [{'cid': 'G', 'subject': 'Q1 vendor review', 'responses': 'Replied: Sam Lee, Priya Shah. Waiting: Alex Kim.'}]}
        self.assertEqual(g.ack_reply_gaps(result, bad), [('W1', 'Q1 vendor review (Sam Lee, Priya Shah only acknowledged, list them under Waiting)')])
        good = {'waiting': [{'cid': 'G', 'subject': 'Q1 vendor review', 'responses': 'Replied: none. Waiting: Alex Kim, Sam Lee, Priya Shah.'}]}
        self.assertEqual(g.ack_reply_gaps(result, good), [])
        result['awaiting'][0]['repliesAfter'].append({'from': 'n@corp.com', 'ack': False})
        self.assertEqual(g.ack_reply_gaps(result, bad), [('W1', 'Q1 vendor review (Sam Lee only acknowledged, list them under Waiting)')])


class PromiseDueTests(unittest.TestCase):
    def test_an_undated_promise_to_a_dated_request_needs_the_request_date(self):
        result = {'conversations': [{'cid': 'G', 'subject': 'Q1 vendor review', 'promises': ['Yes, I will.'], 'requestDated': True}], 'awaiting': []}
        bad = {'commitments': {'mine': [], 'others': [{'cid': 'G', 'who': 'Sam Lee', 'what': 'Send the Q1 vendor costs', 'due': 'No due date'}]}}
        self.assertEqual(g.promise_due_gaps(result, bad), [('I1', 'Q1 vendor review (the promise answers your request, which has a date, use that date as the due)')])
        good = {'commitments': {'mine': [], 'others': [{'cid': 'G', 'who': 'Sam Lee', 'what': 'Send the Q1 vendor costs', 'due': 'Dec 7, 2026 (Mon)'}]}}
        self.assertEqual(g.promise_due_gaps(result, good), [])
        result['conversations'][0]['requestDated'] = False
        self.assertEqual(g.promise_due_gaps(result, bad), [])

    def test_a_promise_that_waits_on_something_keeps_its_tied_due(self):
        def result(promise):
            return {'conversations': [{'cid': 'G', 'subject': 'Q1 vendor review', 'promises': [promise], 'requestDated': True, 'dated': False}], 'awaiting': []}
        tied = {'commitments': {'mine': [], 'others': [{'cid': 'G', 'who': 'Sam Lee', 'what': 'Send the Q1 vendor costs', 'due': 'No due date (tied to: once the vendor confirms)'}]}}
        for promise in ('Yes, I will once the vendor confirms the numbers.', "I'll check with finance first."):
            self.assertEqual(g.promise_due_gaps(result(promise), tied), [], promise)
            self.assertEqual(g.due_gaps(result(promise), tied), [], promise)
        self.assertEqual(len(g.promise_due_gaps(result('Yes, I will.'), tied)), 1)

    def test_the_due_check_accepts_the_request_date_on_an_undated_promise(self):
        result = {'conversations': [{'cid': 'G', 'subject': 'Q1 vendor review', 'promises': ['Yes, I will.'], 'requestDated': True, 'dated': False}], 'awaiting': []}
        good = {'commitments': {'mine': [], 'others': [{'cid': 'G', 'who': 'Sam Lee', 'what': 'Send the Q1 vendor costs', 'due': 'Dec 7, 2026 (Mon)'}]}}
        self.assertEqual(g.due_gaps(result, good), [])
        self.assertEqual(g.promise_due_gaps(result, good), [])
        result['conversations'][0]['requestDated'] = False
        self.assertEqual(len(g.due_gaps(result, good)), 1)


class WaitingNamesTests(unittest.TestCase):
    def test_the_responses_reader_keeps_addresses_whole(self):
        line = 'Replied: Bob Singh <bob.singh.test@mail.example>. Waiting: nobody.test@mail.example and Carol Reyes.'
        self.assertEqual(g.responses_part(line, 'replied'), ['Bob Singh <bob.singh.test@mail.example>'])
        self.assertEqual(g.responses_part(line, 'waiting'), ['nobody.test@mail.example', 'Carol Reyes'])
        self.assertEqual(g.responses_part('Replied: none.', 'replied'), [])

    def test_a_recipient_named_by_address_counts_under_waiting(self):
        result = {'conversations': [], 'awaiting': [{'cid': 'S', 'subject': 'Delivery confirmation request', 'to': ['nobody.test@mail.example', 'jo.evans@mail.example'],
                  'cc': [], 'names': {}, 'repliesAfter': []}]}
        for responses in ('Waiting: nobody.test@mail.example, jo.evans@mail.example.',
                          'Waiting: Nobody <nobody.test@mail.example>, Jo Evans <jo.evans@mail.example>',
                          'Answered by none. Waiting: nobody.test@mail.example and jo.evans@mail.example'):
            board = {'waiting': [{'cid': 'S', 'subject': 'Delivery confirmation request', 'responses': responses}]}
            self.assertEqual(g.waiting_name_gaps(result, board), [], responses)

    def test_every_to_recipient_without_a_real_reply_is_named_under_waiting(self):
        result = {'conversations': [], 'awaiting': [{'cid': 'S', 'subject': 'Sign-off request', 'to': ['alice.morgan.test@mail.example'], 'cc': ['bob.singh.test@mail.example'],
                  'names': {}, 'repliesAfter': [{'from': 'bob.singh@evincedev.in', 'ack': False, 'auto': False}]}]}
        bad = {'waiting': [{'cid': 'S', 'subject': 'Sign-off request', 'responses': 'Answered by Bob Singh'}]}
        self.assertEqual(g.waiting_name_gaps(result, bad), [('W1', 'Sign-off request (name alice.morgan.test@mail.example under Waiting, no real reply from them yet)')])
        good = {'waiting': [{'cid': 'S', 'subject': 'Sign-off request', 'responses': 'Answered by Bob Singh. Waiting: Alice Morgan.'}]}
        self.assertEqual(g.waiting_name_gaps(result, good), [])


class NoPromiseOnYourRequestTests(unittest.TestCase):
    def test_a_promise_in_reply_to_your_request_cannot_be_nopromise(self):
        result = {'conversations': [{'cid': 'G', 'subject': 'Q1 vendor review', 'promises': ['Yes, I will.'], 'openPromises': 1, 'answersRequest': True}], 'awaiting': []}
        gaps = g.commitment_gaps(result, {}, {'I1': 'NOPROMISE: just an acknowledgement of the request'})
        self.assertEqual(len(gaps), 1)
        self.assertIn('answers your own request', gaps[0][1])
        result['conversations'][0]['answersRequest'] = False
        self.assertEqual(g.commitment_gaps(result, {}, {'I1': 'NOPROMISE: promise is made to Dana, not to you'}), [])


class DueWordingTests(unittest.TestCase):
    def test_a_promise_answering_a_dated_request_shows_a_full_date(self):
        result = {'conversations': [{'cid': 'G', 'subject': 'Q1 vendor review', 'promises': ['Yes, I will.'], 'requestDated': True}], 'awaiting': []}
        for due in ('Monday', 'By Monday from your request'):
            board = {'commitments': {'mine': [], 'others': [{'cid': 'G', 'due': due}]}}
            self.assertEqual(len(g.promise_due_gaps(result, board)), 1, due)
        board = {'commitments': {'mine': [], 'others': [{'cid': 'G', 'due': 'Dec 7, 2026 (Mon)'}]}}
        self.assertEqual(g.promise_due_gaps(result, board), [])


class CardNameTests(unittest.TestCase):
    def test_names_in_responses_match_the_card_recipients(self):
        result = {'conversations': [], 'awaiting': [{'cid': 'G', 'subject': 'Q1 vendor review'}]}
        bad = {'waiting': [{'cid': 'G', 'recipients': 'Alex Kim, Sam Lee', 'responses': 'Replied: none. Waiting: Jo Evans, Sam Lee.'}]}
        self.assertEqual(g.card_name_gaps(result, bad), [('W1', 'Q1 vendor review (Jo Evans is not named that way in the card recipients, use one spelling)')])
        good = {'waiting': [{'cid': 'G', 'recipients': 'Alex Kim, Sam Lee', 'responses': 'Replied: none. Waiting: Alex Kim, Sam Lee.'}]}
        self.assertEqual(g.card_name_gaps(result, good), [])


class FullDateFormsTests(unittest.TestCase):
    def test_every_common_full_date_form_counts(self):
        for due in ('Dec 7, 2026 (Mon)', 'December 7, 2026', 'Monday, December 7, 2026', 'Dec 7 2026', 'Mon Dec 7, 2026 by EOD', '2026-12-07'):
            self.assertTrue(g.FULL_DATE.search(due), due)
        for due in ('Monday', 'By Monday from your request', 'next week', 'Dec 7'):
            self.assertFalse(g.FULL_DATE.search(due), due)


class WeakPrepLinkTests(unittest.TestCase):
    def test_cancellation_and_low_confidence_links_are_dropped_with_their_status(self):
        body = ['Medium: Canceled: Vendor call', 'The related vendor call was canceled. No decisions are recorded.', 'Open: Confirm whether this meeting is distinct.',
                'High: Budget sync numbers', 'Dana asked for the numbers before the sync.',
                'Rilascio completato (low confidence)', 'Release completed successfully. Nothing remains open.',
                'Medium confidence: Standup cancellation recorded. No decisions or open actions are documented.',
                'Link: https://outlook.office.com/mail/x']
        self.assertEqual(g.drop_weak_links(body), ['High: Budget sync numbers', 'Dana asked for the numbers before the sync.', 'Link: https://outlook.office.com/mail/x'])

    def test_a_real_line_with_i_am_doing_something_is_kept(self):
        self.assertEqual(g.prep_line('Open: Bob wrote "I\u2019m waiting on the signed contract".'), 'Open: Bob wrote "I\u2019m waiting on the signed contract".')
        self.assertEqual(g.prep_line('The inbox has more than one page, so I\u2019m continuing the required pagination.'), '')
        self.assertEqual(g.prep_line('I\u2019m exhausting the inbox page before selecting threads.'), '')


class UnsummarizedOverlapTests(unittest.TestCase):
    def test_an_unsummarized_meeting_keeps_its_overlap_alert(self):
        d = tempfile.mkdtemp()
        events, _ = t.load_events([calendar_file(d)])
        clash = next(e for e in events if t.clashes(e, events))
        board = {'meetings': {'entries': [], 'unsummarized': [f"{clash['title']}, {clash['start']}"]}}
        g.meeting_lines(board, events)
        self.assertIn('Alert: overlaps', board['meetings']['unsummarized'][0])


class OwnInviteLinkTests(unittest.TestCase):
    def test_the_meetings_own_invite_is_not_prep_material(self):
        body = ['High: Orion check-in', 'Invite sent to Alice Morgan with Teams and dial-in details.', 'No decisions or open actions are recorded.',
                'High: Budget numbers', 'Dana asked for the numbers before the sync.']
        self.assertEqual(g.drop_weak_links(body, 'Orion check-in'), ['High: Budget numbers', 'Dana asked for the numbers before the sync.'])
        one = ['High confidence: Invite sent to Alice Chen. No decisions documented.', 'Open: Review Pluto status and agree on next steps.']
        self.assertEqual(g.drop_weak_links(one, 'Pluto check-in'), [])
        named = ['High: Budget sync invitation', 'Google Meet invite confirms the organizer and scheduled time.', 'High: Invitation received from Alex Kim.']
        self.assertEqual(g.drop_weak_links(named, 'Budget sync'), [])


class PromiserTests(unittest.TestCase):
    def test_a_commitment_row_names_the_person_who_promised(self):
        result = {'conversations': [{'cid': 'G', 'subject': 'Q1 vendor review', 'promises': ['Yes, I will.'], 'promisers': ['sam@mail.example'],
                                     'names': {'sam@mail.example': 'Sam Lee', 'n@corp.com': 'Priya Shah'}}], 'awaiting': []}
        bad = {'commitments': {'mine': [], 'others': [{'cid': 'G', 'who': 'Priya Shah', 'what': 'Send the Q1 vendor costs'}]}}
        self.assertEqual(g.promiser_gaps(result, bad), [('I1', 'Q1 vendor review (the promise was made by Sam Lee, not Priya Shah)')])
        good = {'commitments': {'mine': [], 'others': [{'cid': 'G', 'who': 'Sam Lee', 'what': 'Send the Q1 vendor costs'}]}}
        self.assertEqual(g.promiser_gaps(result, good), [])

    def test_a_loose_invite_sent_line_is_dropped(self):
        body = ['Invite sent to Alice Morgan with Teams meeting details.', 'No decisions are recorded. Open: discussion topics and next steps.']
        self.assertEqual(g.drop_weak_links(body, 'Orion check-in'), [])
        self.assertEqual(g.drop_weak_links(['No related email found'], 'Ops review'), ['No related email found'])

    def test_a_link_to_the_meetings_own_invite_is_dropped(self):
        body = ['High: Orion check-in', 'Scheduled with Teams details included.', 'No decisions recorded. Discussion outcomes and next steps remain open.']
        self.assertEqual(g.drop_weak_links(body, 'Orion check-in'), [])
        agenda = ['High: Orion check-in', 'Alice sent the agenda: budget and hiring.']
        self.assertEqual(g.drop_weak_links(agenda, 'Orion check-in'), agenda)

    def test_a_retrieving_note_is_a_working_line(self):
        self.assertEqual(g.prep_line('The first inbox page contains a continuation token, so I\u2019m retrieving the remaining required page before matching threads.'), '')
