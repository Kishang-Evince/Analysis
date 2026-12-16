import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
RENDER = os.path.join(HERE, '..', 'scripts', 'render.py')


def card(**over):
    base = dict(person='Carol Reyes', subject='Q3 numbers', ask='Confirm.', action='Reply.', confidence='High', ownership='Direct',
                messages='1', why='Direct ask.', due='Oct 16, 2026 (Fri), passed', original='O1', latest='L1')
    base.update(over)
    return base


def board(**over):
    base = dict(asOf='Oct 23, 2026',
                must=[card(link='https://outlook.office.com/mail/a'), card(person='Al Vo', subject='Budget')],
                waitingYou=[], review=[card(person='Jo Kim', subject='Audit')],
                waiting=[dict(recipients='Bob Singh', subject='Quote', daysWaiting=9, asked='Send it.', sent='Oct 14', staleness='Overdue', followUp='Nudge.')],
                commitments=dict(mine=[dict(who='Dan Lee', what='Ship the deck', due='Oct 24', status='In progress', overdue=True)], others=[]),
                meetings=dict(entries=['Weekly sync, 10am\n- open point one'], unsummarized=[]), notes=['A note.'], summary='ok')
    base.update(over)
    return base


def run_email(data):
    d = tempfile.mkdtemp()
    src, out = os.path.join(d, 'b.json'), os.path.join(d, 'b.html')
    with open(src, 'w', encoding='utf-8') as f:
        json.dump(data, f)
    proc = subprocess.run([sys.executable, '-I', RENDER, src, out, '--mode', 'email'], capture_output=True, text=True)
    html = None
    if os.path.exists(out):
        with open(out, encoding='utf-8') as fh:
            html = fh.read()
    return proc, html, (json.loads(proc.stdout) if proc.returncode == 0 else None)


class EmailPage(unittest.TestCase):
    def setUp(self):
        self.proc, self.html, self.summary = run_email(board())

    def test_email_safe(self):
        self.assertEqual(self.proc.returncode, 0, self.proc.stderr)
        for bad in ('<script', '<iframe', '<form', '<button', '<input', 'onclick', 'GleanBridge'):
            self.assertNotIn(bad, self.html)
        for css in ('var(--', 'color-mix', 'display:grid', 'backdrop-filter'):
            self.assertNotIn(css, self.html)

    def test_title_is_the_brief_type(self):
        self.assertIn('>Daily <span', self.html)
        self.assertIn('>brief</span></h1>', self.html)
        self.assertIn('<title>Daily brief, Oct 23, 2026</title>', self.html)
        self.assertNotIn('Morning', self.html.split('<body')[1])
        self.assertNotIn('End-of-day', self.html)

    def test_kpi_tiles_are_static_and_correct(self):
        for label, value in (('Must do today', 2), ('Waiting on your response', 0), ('Waiting on others', 1), ('Review quickly', 1), ('Commitments', 1), ('Meeting prep', 1)):
            self.assertRegex(self.html, rf'{label}</span></td></tr><tr><td[^>]*>{value}')
        self.assertEqual(self.html.count('VIP or topic: '), 6)
        self.assertNotIn('href="#', self.html)

    def test_buttons_never_wrap(self):
        self.assertRegex(self.html, r'<a [^>]*white-space:nowrap[^>]*>Open this run in Glean &#8599;</a>')

    def test_open_this_run_button_opens_the_run_chat_when_the_board_has_a_chat_id(self):
        cid = '87293288bc534284be30a1b50d917dab'
        _, html, _ = run_email(board(chatId=cid))
        self.assertIn('href="https://app.glean.com/chat/' + cid + '?qe=', html)
        self.assertNotIn('/chat/agents/', html)

    def test_open_this_run_button_falls_back_to_the_agent_page_without_a_valid_chat_id(self):
        for bad in (None, '', 'abc', 'x' * 32, '87293288bc534284be30a1b50d917dab/../x'):
            _, html, _ = run_email(board(chatId=bad) if bad is not None else board())
            self.assertIn('href="https://app.glean.com/chat/agents/', html, bad)

    def test_the_email_has_no_open_glean_button(self):
        for extra in ({}, {'chatId': '87293288bc534284be30a1b50d917dab'}, {'chatId': 'abc'}):
            _, html, _ = run_email(board(**extra))
            self.assertNotIn('>Open Glean', html)
            self.assertNotIn('app.glean.com/?qe=', html)
            self.assertEqual(html.count('>Open this run in Glean'), 1)

    def test_divider_lines_sit_in_the_vertical_middle_of_the_pill(self):
        line = ('valign="middle"><table role="presentation" cellpadding="0" cellspacing="0" width="100%"><tr>'
                '<td style="border-top:2px solid #B3261E;font-size:1px;line-height:1px">&nbsp;</td></tr></table></td>')
        self.assertEqual(self.html.count(line), 2)

    def test_divider_pill_sits_left_after_a_short_line_like_the_board(self):
        self.assertIn('<td width="20" valign="middle"><table role="presentation" cellpadding="0" cellspacing="0" width="100%"><tr><td style="border-top:2px solid #B3261E', self.html)
        self.assertNotIn('<td width="50%"', self.html)

    def test_card_number_is_a_square_with_a_10px_radius(self):
        self.assertIn('border:2px solid #B3261E;border-radius:10px;background:#FFE7DE;color:#B3261E;font-size:14px', self.html)

    def test_vip_and_topic_pills_on_a_card_follow_the_section_colour_and_the_header_vip_tags_stay_yellow_but_highlights_are_not_drawn(self):
        pill = 'font-size:11px;line-height:16px;font-weight:bold;padding:2px 10px;border-radius:99px;margin:0 6px 4px 0">'
        _, html, _ = run_email(board(vipLine='VIP: carol | TOPIC: renewal', highlights='Three things matter', must=[card(subject='Renewal terms')],
                                     waitingYou=[card(subject='Reply')]))
        self.assertIn(f'background:#FFE7DE;color:#B3261E;{pill}VIP</span>', html)
        self.assertIn(f'background:#FFE7DE;color:#B3261E;{pill}Topic: renewal</span>', html)
        self.assertIn(f'background:#FFEFB4;color:#84440B;{pill}VIP: carol</span>', html)
        self.assertNotIn('Three things matter', html)

    def test_section_header_reads_count_then_title(self):
        self.assertIn('>2 &middot; Must do today</span>', self.html)
        self.assertIn('>1 &middot; Waiting on others</span>', self.html)
        self.assertNotIn('Must do today &middot;', self.html)

    def test_section_headers_are_larger(self):
        self.assertIn('font-size:15px;font-weight:bold;letter-spacing:.04em;text-transform:uppercase;padding:7px 18px;border-radius:99px', self.html)

    def test_number_badge_and_ask_bar_follow_each_section_colour(self):
        _, html, _ = run_email(board(waitingYou=[card(subject='Reply')]))
        for fg, bg in (('#B3261E', '#FFE7DE'), ('#84440B', '#FFEFB4'), ('#0A5C8A', '#D4EFFF'), ('#4D6A00', '#EDF8C0')):
            self.assertIn(f'border:2px solid {fg};border-radius:10px;background:{bg};color:{fg};font-size:14px', html)
            self.assertIn(f'border-left:4px solid {fg};border-radius:14px', html)

    def test_a_meeting_with_a_thread_link_links_its_title_and_gets_an_outlook_button(self):
        _, html, _ = run_email(board(meetings=dict(entries=['Weekly sync, 10am\n- open point\nLink: https://outlook.office.com/mail/t1',
                                                            'Standup, 9am'], unsummarized=[])))
        self.assertIn('href="https://outlook.office.com/mail/t1"', html)
        self.assertEqual(html.count('>Outlook &#8599;</a>'), 1 + 1)
        self.assertNotIn('Link: https', html)

    def test_a_gated_meeting_entry_is_drawn_with_importance_why_todo_threads_and_heads_up(self):
        entry = ('Budget sync (VIP), Dec 9 10:00 to 10:30\nRevised forecast [demo] | High\nStatus: Forecast expected Friday.\nOpen: Reply to Dana.\n'
                 'Alert: back to back with Vendor call [demo]\nOn the board: Pricing sheet (Dana Whitfield (VP)), due Dec 8, 2026 (Tue), passed')
        _, html, _ = run_email(board(meetings=dict(entries=['Standup, 9am\nAlert: nothing to prep, no related mail or open item', entry], unsummarized=[])))
        for t in ('Prepare first', 'Nothing needed', 'Before the meeting', 'Pricing sheet with Dana Whitfield (VP)', 'Related emails', 'strong match',
                  'Where it stands: Forecast expected Friday.', 'Still open: Reply to Dana.', 'Heads-up: back to back with Vendor call [demo]', 'Why:', 'Before the meeting (1)', 'Related emails (1)'):
            self.assertIn(t, html)
        for t in ('Alert:', 'On the board:'):
            self.assertNotIn(t, html)
        self.assertLess(html.index('Budget sync'), html.index('Standup'))

    def test_the_emailed_items_before_the_meeting_have_their_when_in_brackets_and_a_source_link(self):
        entry = 'Sync, 10am\nOn the board: Q3 numbers (Dana), due Oct 22, 2026 (Thu), passed'
        _, html, _ = run_email(board(meetings=dict(entries=[entry], unsummarized=[])))
        self.assertIn('Q3 numbers with Dana (1 day overdue) <a href="https://outlook.office.com/mail/a"', html)
        self.assertIn('Source &#8599;</a>', html)

    def test_the_emailed_meeting_card_has_no_fold_because_mail_cannot_run_one(self):
        _, html, _ = run_email(board(meetings=dict(entries=['Sync, 10am\nRevised forecast | High\nStatus: Soon.'], unsummarized=[])))
        self.assertNotIn('<details', html)
        self.assertIn('Related emails (1)', html)

    def test_the_updates_label_column_keeps_each_label_on_one_line(self):
        self.assertIn('<td width="118" valign="top" style="padding:2px 8px 2px 0;font-size:12.5px;color:#727272;white-space:nowrap">', self.html)

    def test_commitment_rows_name_the_person_and_carry_an_outlook_button_when_linked(self):
        _, html, _ = run_email(board(commitments=dict(
            mine=[dict(who='Dana Whitfield', what='Send the revised forecast', due='Oct 24', status='Open', link='https://outlook.office.com/mail/c1')],
            others=[dict(who='Ravi Shah', what='Approve the budget', due='Oct 25', status='Waiting')])))
        self.assertIn('Send the revised forecast for Dana', html)
        self.assertIn('Ravi: Approve the budget', html)
        self.assertIn('You promised Dana Whitfield &middot; Due Oct 24', html)
        self.assertIn('Ravi Shah promised you &middot; Due Oct 25', html)
        self.assertIn('href="https://outlook.office.com/mail/c1"', html)
        self.assertEqual(html.count('>Outlook &#8599;</a>'), 2)  # the seeded must card and the linked commitment
        # the tag and the Outlook button have a gap, and the tag column has room from the text
        self.assertIn('<div style="margin:8px 0 0 0"><a href="https://outlook.office.com/mail/c1"', html)
        self.assertIn('<td align="right" valign="top" style="padding:0 0 0 12px">', html)

    def test_meeting_number_badge_is_a_pink_square_like_the_card_numbers(self):
        self.assertIn('border:2px solid #A3245F;border-radius:10px;background:#FFE0EE;color:#A3245F;font-size:13px', self.html)

    def test_commitments_and_meeting_prep_have_their_own_colours(self):
        for title, fg, bg in (('Commitments', '#0B6B5D', '#D3F2EA'), ('Meeting prep', '#A3245F', '#FFE0EE')):
            self.assertIn(f'border-top:2px solid {fg}', self.html)
            self.assertIn(f'background:{bg};color:{fg};font-size:15px', self.html)

    def test_mine_and_others_owe_me_share_one_colour_in_the_email(self):
        _, html, _ = run_email(board(commitments=dict(
            mine=[dict(who='Dan Lee', what='Ship the deck', due='Oct 24', status='Open')],
            others=[dict(who='Ravi Rao', what='Approve the budget', due='Oct 26', status='Open')])))
        self.assertEqual(html.count('border:2px solid #0B6B5D;border-radius:10px;background:#D3F2EA'), 2)
        # four cards come first, so the rows are 5 and 6, the same numbers as on the chat board
        self.assertEqual(re.findall(r'background:#D3F2EA;color:#0B6B5D;font-size:14px;font-weight:bold">([^<]*)</td>', html), ['5', '6'])
        self.assertNotIn('border-radius:17px', html)
        for old in ('#4A3FC2', '#D8D0FF', '#E4DEFF'):
            self.assertNotIn(old, html)

    def test_kpi_tiles_match_the_card_radius_and_wrap_to_rows_of_three(self):
        self.assertEqual(self.html.count('border-left:4px solid #B3261E;border-radius:16px'), 1)
        self.assertIn('<span class="lab" style="letter-spacing:.5px">Must do today</span>', self.html)
        self.assertEqual(self.html.count('class="kpi-td" width="33%"'), 6)

    def test_a_zero_kpi_tile_keeps_its_tone_bar_and_greys_only_the_number(self):
        _, html, _ = run_email(board(waiting=[]))
        self.assertIn('border-left:4px solid #84440B;border-radius:16px', html)
        self.assertRegex(html, r'Waiting on others</span></td></tr><tr><td[^>]*color:#727272">0<')

    def test_the_email_has_a_per_card_outlook_link_when_the_card_has_one(self):
        # only the first must-do card is given a link in board(); every other seeded card has none
        self.assertIn('href="https://outlook.office.com/mail/a"', self.html)
        self.assertEqual(self.html.count('>Outlook &#8599;</a>'), 1)

    def test_no_outlook_link_on_a_card_without_one(self):
        _, html, _ = run_email(board(must=[card(link='')]))
        self.assertNotIn('>Outlook &#8599;</a>', html)

    def test_live_board_button_and_no_ignore_controls(self):
        self.assertEqual(self.html.count('>Open this run in Glean'), 1)
        self.assertEqual(self.html.count('app.glean.com'), 1)
        for gone in ('>Ignore<', 'Select all', 'Select this section', 'Ignored this session', 'type="checkbox"'):
            self.assertNotIn(gone, self.html)

    def test_detail_fields_are_always_shown(self):
        for label in ('What to do', 'Sent to', 'Emails in thread', 'Updates', "Why it's here", 'Due'):
            self.assertIn(label, self.html)
        self.assertRegex(self.html, r'>Original ask</b>.{0,120}>O1<.{0,400}>Latest update</b>.{0,120}>L1<')
        self.assertIn('Follow-up', self.html)

    def test_why_and_due_stay_one_line_joined_by_a_bullet(self):
        self.assertIn("Why it's here:</b> Direct ask. &middot; <b style=\"color:#1B1B1B\">Due:</b> Oct 16, 2026 (Fri), passed</p>", self.html)

    def test_outlook_button_sits_in_the_bottom_strip_not_the_header(self):
        self.assertRegex(self.html, r'<span style="display:inline-block;background:#FFE7DE[^>]*>7 days overdue</span></td></tr></table>')
        self.assertRegex(self.html, r'</table><table[^>]*><tr><td align="right"><a href="https://outlook\.office\.com/mail/a"')

    def test_sections_commitments_meeting_notes(self):
        for t in ('Must do today', 'Waiting on others', 'Review quickly', 'Commitments', 'Meeting prep', 'Ship the deck', 'Weekly sync', 'A note.'):
            self.assertIn(t, self.html)
        self.assertIn('<li style="margin:0 0 3px 0">open point one</li>', self.html)
        self.assertNotIn('**', self.html)
        self.assertNotIn('&middot; Waiting on your response', self.html)

    def test_summary_counts(self):
        self.assertEqual(self.summary['cards'], 4)
        self.assertEqual(self.summary['sections'], {'must': 2, 'waitingYou': 0, 'waiting': 1, 'review': 1})
        self.assertEqual((self.summary['commitment_rows'], self.summary['meeting_cards']), (1, 1))
        self.assertEqual(self.summary['kpis'][0], {'label': 'Must do today', 'value': 2})


class LeftOutSwitch(unittest.TestCase):
    ROWS = [{'subject': 'Newsletter', 'from': 'news@x.com', 'code': 'INFO', 'reason': 'newsletter with no ask', 'link': 'https://o.example/news'}]

    def test_left_out_shows_by_default(self):
        _, html, summary = run_email(board(excluded=self.ROWS))
        self.assertIn('Left out of this brief', html)
        self.assertIn('Newsletter', html)
        self.assertEqual(summary['excluded'], 1)

    def test_left_out_is_not_drawn_when_the_setting_is_no_but_the_rows_stay_counted(self):
        proc, html, summary = run_email(board(excluded=self.ROWS, hide=['leftOut']))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertNotIn('Left out of this brief', html)
        self.assertNotIn('Newsletter', html)
        self.assertEqual(summary['excluded'], 1)
        self.assertIn('Must do today', html)

    def test_leftout_in_hide_does_not_hide_a_section_or_a_tile(self):
        _, html, summary = run_email(board(hide=['leftOut']))
        self.assertEqual([k['label'] for k in summary['kpis']], ['Must do today', 'Waiting on your response', 'Waiting on others', 'Review quickly', 'Commitments', 'Meeting prep'])


class HiddenSections(unittest.TestCase):
    def test_hide_drops_the_named_sections_whatever_the_board_holds(self):
        proc, html, summary = run_email(board(hide=['commitments', 'review']))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        body, left = html.split('Left out of this brief', 1)
        for t in ('Review quickly', 'Commitments', 'Ship the deck', 'Audit'):
            self.assertNotIn(t, body)
        self.assertIn('Audit', left)
        self.assertIn('Waiting on others', html)
        self.assertEqual(summary['commitment_rows'], 0)
        self.assertEqual(summary['sections']['review'], 0)
        self.assertIn('section hidden by a SHOW_ setting', html.split('Left out of this brief', 1)[1])

    def test_an_unknown_hide_entry_is_ignored(self):
        proc, html, _ = run_email(board(hide=['must', 'nonsense']))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn('Must do today', html)


class AnsweredRequests(unittest.TestCase):
    def test_a_sent_request_with_nobody_left_waiting_moves_to_left_out(self):
        done = dict(recipients='Alice Morgan', subject='Delivery confirmation request', daysWaiting=0, asked='Confirm the date.', sent='Dec 3',
                    staleness='Recent', followUp='Not yet.', responses='Replied: Alice Morgan. Waiting: none.')
        proc, html, summary = run_email(board(waiting=[done] + board()['waiting']))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(summary['sections']['waiting'], 1)
        body, left = html.split('Left out of this brief', 1)
        self.assertNotIn('Delivery confirmation request', body)
        self.assertIn('Delivery confirmation request', left)


class WaitingSubjects(unittest.TestCase):
    def test_a_waiting_card_subject_drops_re_and_fwd(self):
        w = dict(recipients='Bob Singh', subject='Re: RE: Quote', daysWaiting=9, asked='Send it.', sent='Oct 14', staleness='Overdue', followUp='Nudge.')
        proc, html, _ = run_email(board(waiting=[w]))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertNotIn('Re: RE: Quote', html)
        self.assertIn('>Quote<', html)


class CountLine(unittest.TestCase):
    def test_the_count_line_never_calls_held_back_mail_noise(self):
        _, html, _ = run_email(board(summary='Inbound: 70 emails excluded (0 already replied to, 70 noise). Outbound: 10 sent emails excluded (informational, no ask).'))
        self.assertNotIn('noise', html)
        self.assertIn('70 with no ask or left for later', html)


class LeftOut(unittest.TestCase):
    def test_the_left_out_list_is_shown_with_subjects_reasons_and_outlook_links(self):
        proc, html, summary = run_email(board(must=[card(link='')], review=[], waiting=[],
          excluded=[{'subject': 'Newsletter', 'from': 'news@x.com', 'code': 'INFO', 'reason': 'newsletter with no ask', 'link': 'https://o.example/news'},
          {'subject': 'Old ask', 'from': 'a@x.com', 'code': 'IGNORED', 'reason': 'Ignored earlier', 'link': ''}]))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        for need in ('Left out of this brief', 'Newsletter', 'news@x.com', 'No ask', 'newsletter with no ask', 'Old ask', 'Ignored'):
            self.assertIn(need, html)
        self.assertIn('href="https://o.example/news"', html)
        # the excluded list links the subject only, it never gets the per-card Open in Outlook button
        self.assertEqual(html.count('Open in Outlook'), 0)
        self.assertEqual(summary['excluded'], 2)

    def test_no_list_when_nothing_was_left_out(self):
        self.assertNotIn('Left out of this brief', run_email(board())[1])


class Variants(unittest.TestCase):
    def test_daily_title_and_tiles(self):
        _, html, _ = run_email(board())
        self.assertIn('>Daily <span', html)
        self.assertIn('>brief</span></h1>', html)
        for label in ('Must do today', 'Waiting on your response', 'Waiting on others', 'Review quickly', 'Commitments', 'Meeting prep'):
            self.assertIn(label, html)
        self.assertNotIn('VIP and topic items', html)
        self.assertNotIn('Open items', html)

    def test_vip_pills_only_when_given_and_no_highlights_or_counts_sentence(self):
        _, html, _ = run_email(board(highlights='Three things matter', vipLine='VIP: dana | VIP: alice'))
        self.assertIn('VIP: dana', html)
        self.assertIn('VIP: alice', html)
        self.assertNotIn('Highlights', html)
        self.assertNotIn('Three things matter', html)
        self.assertNotIn('Needs you today', html)
        self.assertNotIn('Start with the first card', html)

    def test_the_footer_summary_goes_with_the_left_out_list(self):
        _, shown, _ = run_email(board(summary='Inbound: 6 emails excluded.'))
        self.assertIn('Inbound: 6 emails excluded.', shown)
        _, hidden, _ = run_email(board(summary='Inbound: 6 emails excluded.', hide=['leftOut']))
        self.assertNotIn('Inbound: 6 emails excluded.', hidden)

    def test_empty_board_has_message_and_no_tiles_or_button(self):
        empty = board(must=[], review=[], waiting=[], commitments=dict(mine=[], others=[]), meetings=dict(entries=[], unsummarized=[]))
        proc, html, _ = run_email(empty)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn('Inbox is clear.', html)
        for gone in ('Must do overdue', '>Open this run in Glean', '>Open Glean &#8599;'):
            self.assertNotIn(gone, html)

    def test_an_old_mode_key_changes_nothing(self):
        for mode in ('morning', 'end-of-day', 'weekly'):
            proc, html, summary = run_email(board(mode=mode))
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn('>Daily <span', html)
            self.assertIn('Must do today', html)
            self.assertNotIn('mode', summary)

    def test_hostile_values_are_escaped(self):
        _, html, _ = run_email(board(must=[card(subject='<b>x</b>', link='https://x" onmouseover="evil()')]))
        self.assertNotIn('<b>x</b>', html)
        self.assertIn('&lt;b&gt;x&lt;/b&gt;', html)
        self.assertNotIn('onmouseover="evil()"', html)


if __name__ == '__main__':
    unittest.main()


class RefusedBoard(unittest.TestCase):
    def test_a_board_the_gate_refused_is_never_rendered_or_mailed(self):
        proc, html, _ = run_email(board(gate='refused', gateRefusal='due dates need work on 1 rows\nI3|Risk slide (no calendar meeting matches)'))
        self.assertEqual(proc.returncode, 3)
        self.assertIsNone(html)
        self.assertIn('I3|Risk slide', proc.stdout)

    def test_a_board_the_gate_passed_renders(self):
        proc, html, _ = run_email(board(gate='ok'))
        self.assertEqual(proc.returncode, 0)
        self.assertIsNotNone(html)


class CommitmentNoControls(unittest.TestCase):
    def test_email_commitment_row_has_no_checkbox_and_no_number(self):
        data = dict(asOf='Oct 23, 2026', must=[], waitingYou=[], waiting=[], review=[], notes=[], summary='ok', ignored=[], hidden=0,
                    meetings=dict(entries=[], unsummarized=[]),
                    commitments=dict(mine=[dict(who='Dan Lee', what='Ship the deck', due='Oct 24', status='Open', cid='M1')], others=[]))
        proc, html, _ = run_email(data)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn('Ship the deck', html)
        self.assertNotIn('type="checkbox"', html)
        self.assertNotIn('data-n=', html)
