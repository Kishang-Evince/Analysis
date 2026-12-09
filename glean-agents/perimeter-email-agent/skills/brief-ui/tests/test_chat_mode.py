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
    base = dict(person='Carol Reyes', subject='Q3 numbers', ask='Confirm.', action='Reply.', confidence='High',
                ownership='Direct', messages='1', why='Direct ask.', due='Oct 16, 2026 (Fri), passed', original='O1', latest='L1')
    base.update(over)
    return base


def board(**over):
    base = dict(mode='morning', asOf='Oct 23, 2026',
                must=[card(link='https://outlook.office.com/mail/a'), card(person='Al Vo', subject='Budget'), card(person='Jo Kim', subject='Audit')],
                waitingYou=[], waiting=[dict(recipients='Bob Singh', subject='Quote', daysWaiting=9, asked='Send it.', sent='Oct 14',
                                              staleness='Overdue', followUp='Nudge.', link='https://outlook.office.com/mail/w')],
                review=[],
                commitments=dict(mine=[dict(who='Dan Lee', what='Ship the deck', due='Oct 24', status='In progress')], others=[]),
                meetings=dict(entries=['Weekly sync, 10am\n- open point one'], unsummarized=[]),
                notes=[], summary='ok', ignored=[], hidden=0)
    base.update(over)
    return base


def run_chat(data, *extra):
    d = tempfile.mkdtemp()
    src, out = os.path.join(d, 'board.json'), os.path.join(d, 'board.html')
    with open(src, 'w', encoding='utf-8') as f:
        json.dump(data, f)
    env = dict(os.environ, BOARD_WIDGET_MAIL_GLOB=os.path.join(d, 'no_mail_*.json'), BOARD_WIDGET_GATE=os.path.join(d, 'no_gate.py'))
    proc = subprocess.run([sys.executable, '-I', RENDER, src, out, '--mode', 'chat', *extra], capture_output=True, text=True, env=env)
    html = None
    if os.path.exists(out):
        with open(out, encoding='utf-8') as fh:
            html = fh.read()
    summary = json.loads(proc.stdout) if proc.returncode == 0 else None
    with open(src, encoding='utf-8') as fh:
        after = json.load(fh)
    return proc, html, summary, after


class ChatPage(unittest.TestCase):
    def setUp(self):
        self.proc, self.html, self.summary, _ = run_chat(board())

    def test_title_is_the_brief_type_and_page_is_a_full_document(self):
        self.assertEqual(self.proc.returncode, 0, self.proc.stderr)
        self.assertTrue(self.html.startswith('<!doctype html>'))
        self.assertIn('<h1>Morning <em>brief</em></h1>', self.html)
        self.assertNotIn('Outlook Action Board', self.html.split('<body')[1])

    def test_kpi_tiles_link_to_their_sections(self):
        for label, value in (('Must do today', 3), ('Waiting on your response', 0), ('Waiting on others', 1), ('Review quickly', 0), ('Commitments', 1), ('Meeting prep', 1)):
            self.assertRegex(self.html, rf'<span class="lab">{label}</span><b><span class="v"[^>]*>{value}')
        self.assertEqual(self.html.count('VIP or topic: '), 6)
        self.assertIn('href="#sec-commit"', self.html)
        self.assertIn('href="#sec-meet"', self.html)
        self.assertIn('href="#sec-must"', self.html)
        self.assertIn('href="#sec-waiting"', self.html)
        self.assertIn('id="sec-must"', self.html)

    def test_a_vip_card_is_counted_in_its_section_tile_note(self):
        _, html, _, _ = run_chat(board(mode='morning', must=[card(vip=True), card(subject='Late')]))
        self.assertIn('VIP or topic: 1', html)
        self.assertIn('data-vip="1"', html)
        self.assertNotIn('VIP and topic items', html)
        self.assertIn('data-vip="0"', html)
        self.assertIn("k[0]==='vip'", html)

    def test_toolbar_checkboxes_and_buttons(self):
        for needle in ('id="toolbar"', 'id="all"', 'id="go"', 'data-selsec="must"', 'aria-label="Select card 1"', 'aria-label="Select card 4"'):
            self.assertIn(needle, self.html)
        self.assertEqual(self.html.count('class="pick"'), 4)
        self.assertNotIn('data-act="ignore"', self.html)
        self.assertNotIn('approve', self.html.lower())

    def test_open_in_outlook_only_when_the_card_has_an_https_link(self):
        self.assertEqual(self.html.count('Open in Outlook'), 2)
        self.assertIn('href="https://outlook.office.com/mail/a"', self.html)
        self.assertIn('rel="noopener noreferrer"', self.html)

    def test_kpi_tone_bar_is_a_left_border_that_follows_the_radius(self):
        self.assertIn('.kpi.bad{--kc:var(--bad)}', self.html)
        self.assertIn('.kpi.warn{--kc:var(--warn)}', self.html)
        self.assertIn('.kpi.blue{--kc:var(--accent)}', self.html)
        self.assertIn('border-left:4px solid var(--kc)', self.html)
        self.assertNotIn('.kpi::before', self.html)

    def test_kpi_hover_shows_the_tiles_own_colour_border(self):
        self.assertIn('.kpi:hover{transform:translateY(-2px);border-color:var(--kc);', self.html)
        self.assertNotIn('.kpi.bad,.kpi.bad:hover', self.html)

    def test_vip_and_topic_pills_on_a_card_follow_the_section_colour_but_the_header_ones_stay_yellow(self):
        self.assertIn('.card .pill.vip{background:var(--tcs);color:var(--tc)}', self.html)
        self.assertIn('.pill.vip{background:var(--warn-soft);border-color:transparent;color:var(--warn)}', self.html)

    def test_the_select_box_on_a_card_says_select_to_ignore(self):
        self.assertEqual(self.html.count('<span>Select to Ignore</span>'), 4)
        self.assertNotIn('<span>Select</span>', self.html)

    def test_a_tile_with_nowhere_to_jump_loses_its_hover(self):
        self.assertIn('.kpi.zero,.kpi.nolink{pointer-events:none;cursor:default}', self.html)
        self.assertIn('.kpi.zero .go,.kpi.nolink .go{display:none}', self.html)
        self.assertIn("classList.toggle('nolink'", self.html)

    def test_section_headers_are_larger(self):
        self.assertIn('padding:7px 18px;font:700 15px var(--sans)', self.html)

    def test_the_select_box_on_a_card_follows_the_section_colour(self):
        for rule in ('.card .chk input{border-color:var(--tc)}',
                     '.card .chk input:checked{background:var(--tc);border-color:var(--tc)}',
                     '.card .chk input:focus-visible{outline-color:color-mix(in srgb,var(--tc) 45%,transparent)}'):
            self.assertIn(rule, self.html)
        self.assertIn('.chk input:checked{background:var(--accent);border-color:var(--accent)}', self.html)

    def test_card_number_is_a_square_with_a_10px_radius(self):
        self.assertIn('.rank{flex:none;width:34px;height:34px;border-radius:10px;', self.html)

    def test_every_card_item_follows_its_section_colour(self):
        _, html, _, _ = run_chat(board(waitingYou=[card(subject='Reply')], review=[card(subject='Glance')]))
        for key, tone in (('must', 'bad'), ('waitingYou', 'warn'), ('waiting', 'teal'), ('review', 'green')):
            self.assertRegex(html, rf'<article class="card" data-n="\d+" data-sec="{key}"[^>]*data-tone="{tone}"')
            self.assertIn(f'.card[data-tone="{tone}"]{{--tc:var(--{tone});--tcs:var(--{tone}-soft)}}', html)
        self.assertIn('.rank{flex:none;width:34px;height:34px;border-radius:10px;border:2px solid var(--tc);background:var(--tcs);color:var(--tc);', html)
        self.assertIn('border-left:4px solid var(--tc)', html)
        self.assertIn('details.more summary{cursor:pointer;color:var(--tc);', html)
        self.assertIn('.card:hover{border-color:var(--tc);', html)
        self.assertIn('.card.sel{border-color:var(--tc);', html)
        self.assertNotIn('.wait ', html)

    def test_why_and_due_are_joined_by_a_middle_dot(self):
        self.assertIn("Why it's here:</b> Direct ask. &middot; <b>Due:</b> Oct 16, 2026 (Fri), passed", self.html)

    def test_live_board_button_and_detail_fold(self):
        self.assertNotIn('live board', self.html.lower())
        self.assertNotIn('Glean Agent', self.html)
        self.assertIn('<details class="more">', self.html)
        self.assertIn('<div class="upd"><div><b>Original ask</b><span>O1</span></div><div><b>Latest update</b><span>L1</span></div></div>', self.html)

    def test_commitments_and_meeting_prep_are_cards_not_markdown(self):
        self.assertIn('Ship the deck', self.html)
        self.assertIn('Weekly sync', self.html)
        self.assertIn('<li>open point one</li>', self.html)
        self.assertNotIn('**', self.html)

    def test_summary_lists_numbers_and_kpis(self):
        self.assertEqual(self.summary['numbers'][0], {'n': 1, 'subject': 'Q3 numbers', 'section': 'must'})
        self.assertEqual(self.summary['numbers'][3], {'n': 4, 'subject': 'Quote', 'section': 'waiting'})
        self.assertEqual(self.summary['cards'], 4)
        self.assertEqual(self.summary['kpis'][0], {'label': 'Must do today', 'value': 3})

    def test_page_carries_what_the_script_needs_to_show_an_ignore_at_once(self):
        self.assertIn('id="ign" hidden', self.html)
        self.assertIn('id="igrid"', self.html)
        self.assertIn('id="ign-n"', self.html)
        self.assertIn('data-days="7"', self.html)
        for calc in ('sec:must', 'sec:waiting', 'sec:waitingYou', 'sec:review'):
            self.assertIn(f'data-calc="{calc}"', self.html)
        self.assertIn('Ignoring', self.html)
        self.assertIn("'Undo '+ns.join(',')", self.html)
        self.assertNotIn('Pending approval', self.html)

    def test_js_sends_the_ignore_and_undo_messages_through_the_bridge(self):
        self.assertIn('GleanBridge', self.html)
        self.assertIn("'Ignore '+ns.join(',')", self.html)
        self.assertIn("'Undo '", self.html)


class ScriptMarkedVip(unittest.TestCase):
    def test_a_vip_on_the_saved_list_is_tagged_and_counted_without_the_agent_marking_it(self):
        _, html, _, _ = run_chat(board(mode='morning', vipLine='VIP: dana', must=[card(person='Dana Whitfield (VP)')]))
        self.assertIn('data-vip="1"', html)
        self.assertIn('VIP or topic: 1', html)


class CompletedCommitments(unittest.TestCase):
    def test_a_completed_commitment_is_not_shown(self):
        _, html, summary, _ = run_chat(board(commitments=dict(mine=[dict(who='Carol Reyes', what='Share the deck', status='Completed'),
                                                                    dict(who='Dana Whitfield', what='Send the forecast', status='Open')], others=[])))
        self.assertNotIn('Share the deck', html)
        self.assertIn('Send the forecast', html)
        self.assertEqual(summary['commitment_rows'], 1)


class GreetingAsk(unittest.TestCase):
    def test_a_card_whose_ask_is_only_a_greeting_is_sent_back_instead_of_drawn(self):
        # seen live: four cards read "Hi Kishan," because the first line of the email was copied into ask
        proc, html, _, _ = run_chat(board(must=[card(subject='Security questionnaire', ask='Hi Kishan,'), card(subject='Budget')],
                                          waiting=[dict(recipients='Bob', subject='Quote', daysWaiting=2, asked='Hello Bob,')]))
        self.assertEqual(proc.returncode, 3, proc.stderr)
        self.assertIn('Security questionnaire', proc.stdout)
        self.assertIn('Quote', proc.stdout)
        self.assertNotIn('Budget', proc.stdout)
        self.assertIn('greeting', proc.stdout)

    def test_a_real_ask_is_drawn(self):
        proc, html, _, _ = run_chat(board(must=[card(ask='Send the answers by Friday.')]))
        self.assertEqual(proc.returncode, 0, proc.stderr)


class CommitmentRows(unittest.TestCase):
    def setUp(self):
        _, self.html, _, _ = run_chat(board(commitments=dict(
            mine=[dict(who='Dana Whitfield', what='Send the revised forecast', due='Oct 24', status='Open', link='https://outlook.office.com/mail/c1')],
            others=[dict(who='Ravi Shah', what='Approve the budget', due='Oct 25', status='Waiting')])))

    def test_row_names_the_person_in_the_headline_and_says_who_promised_whom(self):
        self.assertIn('<b>Send the revised forecast for Dana</b>', self.html)
        self.assertIn('You promised Dana Whitfield &middot; Due Oct 24', self.html)
        self.assertIn('Ravi Shah promised you &middot; Due Oct 25', self.html)

    def test_only_a_row_with_a_link_gets_the_outlook_button(self):
        self.assertIn('<a class="btn sm" href="https://outlook.office.com/mail/c1" target="_blank" rel="noopener noreferrer">Open in Outlook', self.html)
        row = self.html.split('Ravi Shah promised you')[1].split('</div></div>')[0]
        self.assertNotIn('Open in Outlook', row)


class UpdatesColumn(unittest.TestCase):
    def test_the_label_column_is_wide_enough_for_the_longest_label_on_one_line(self):
        # Original ask, Latest update, Other asks and Also waiting on wrapped onto two lines at a 64px column
        _, html, _, _ = run_chat(board())
        self.assertIn('.upd b{flex:none;width:118px;white-space:nowrap;', html)


class MeetingColour(unittest.TestCase):
    def test_meeting_cards_follow_the_pink_section_colour(self):
        _, html, _, _ = run_chat(board(meetings=dict(entries=['Weekly sync, 10am\n- open point'], unsummarized=[])))
        self.assertIn('<div class="crow meetrow"><span class="badge meet">1</span>', html)
        self.assertIn('.badge.meet{background:var(--pink-soft);color:var(--pink);border:2px solid var(--pink);border-radius:10px}', html)
        self.assertIn('.meetrow:hover{border-color:var(--pink)}', html)


class MeetingLink(unittest.TestCase):
    def test_a_meeting_with_a_thread_link_is_one_click_to_the_email(self):
        _, html, _, _ = run_chat(board(meetings=dict(entries=['Weekly sync, 10am\n- open point\nLink: https://outlook.office.com/mail/t1',
                                                              'Standup, 9am'], unsummarized=[])))
        self.assertIn('<a class="stretch" href="https://outlook.office.com/mail/t1" target="_blank" rel="noopener noreferrer">Weekly sync</a>', html)
        self.assertEqual(html.count('class="stretch"'), 1)
        self.assertNotIn('Link: https', html)
        self.assertIn('.meetrow{position:relative}', html)
        self.assertIn('.stretch::after{content:"";position:absolute;inset:0}', html)


class SectionHeader(unittest.TestCase):
    def test_header_reads_count_then_title_and_the_recount_targets_the_count(self):
        _, html, _, _ = run_chat(board())
        self.assertIn('<span class="n">3</span> &middot; Must do today</button>', html)
        self.assertNotIn('Must do today &middot;', html)
        with open(os.path.join(HERE, '..', 'assets', 'chat.js'), encoding='utf-8') as f:
            js = f.read()
        self.assertIn("$('.n',h)", js)
        self.assertNotIn("$('.pill',h)", js)


class Highlights(unittest.TestCase):
    def block(self, text):
        _, html, _, _ = run_chat(board(highlights=text))
        return html.split('Highlights')[1].split('</div></div>')[0]

    def test_every_point_is_a_bullet_even_a_single_one(self):
        for text, n in (('One thing matters.', 1), ('Dana needs the deck. Bob needs a quote.', 2),
                        ('Dana needs the deck. Bob needs a quote. Carol waits.', 3)):
            b = self.block(text)
            self.assertEqual(b.count('<li'), n)
            self.assertNotIn('class="pill', b)


class LeftOut(unittest.TestCase):
    def test_the_left_out_list_shows_subjects_reasons_and_outlook_links_in_a_fold(self):
        proc, html, summary, _ = run_chat(board(excluded=[{'subject': 'Newsletter', 'from': 'news@x.com', 'code': 'INFO', 'reason': 'newsletter with no ask', 'link': 'https://o.example/news'},
          {'subject': 'Old ask', 'from': 'a@x.com', 'code': 'IGNORED', 'reason': 'Ignored earlier', 'link': ''}]))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn('Left out of this brief', html)
        self.assertIn('<details class="left">', html)
        self.assertIn('href="https://o.example/news"', html)
        self.assertIn('>Newsletter</a>', html)
        self.assertIn('Old ask', html)
        self.assertIn('No ask', html)
        self.assertIn('newsletter with no ask', html)
        self.assertEqual(summary['excluded'], 2)

    def test_no_list_when_nothing_was_left_out(self):
        self.assertNotIn('Left out of this brief', run_chat(board())[1])


class IgnoreUndo(unittest.TestCase):
    def test_ignore_recounts_tiles_and_fills_the_ignored_grid(self):
        proc, html, summary, after = run_chat(board(), '--ignore', '2')
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(summary['cards'], 3)
        self.assertRegex(html, r'<span class="lab">Must do today</span><b><span class="v"[^>]*>2')
        self.assertIn('id="igrid"', html)
        self.assertIn('class="ipick" value="1"', html)
        self.assertIn('id="undo-go"', html)
        self.assertIn('id="iall"', html)
        self.assertNotIn('data-act="undo"', html)
        self.assertIn('Ignored this session', html)
        self.assertEqual((len(after['must']), after['hidden'], len(after['ignored'])), (2, 1, 1))

    def test_undo_restores_the_card_and_empties_the_grid(self):
        _, _, _, after = run_chat(board(), '--ignore', '2')
        proc, html, summary, restored = run_chat(after, '--undo', '1')
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual((len(restored['must']), restored['hidden']), (3, 0))
        self.assertIn('id="ign" hidden', html)
        self.assertNotIn('class="itile"', html)
        self.assertRegex(html, r'<span class="lab">Must do today</span><b><span class="v"[^>]*>3')

    def test_hidden_note_shows(self):
        _, html, _, _ = run_chat(board(), '--ignore', '2')
        self.assertIn('Ignored items hidden: 1', html)


class EmptyBoard(unittest.TestCase):
    def test_empty_board_has_message_and_no_controls_or_tiles(self):
        empty = board(must=[], waiting=[], commitments=dict(mine=[], others=[]), meetings=dict(entries=[], unsummarized=[]))
        proc, html, summary, _ = run_chat(empty)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn('Inbox is clear.', html)
        for gone in ('id="toolbar"', 'class="kpis"', 'Open the live board in Glean'):
            self.assertNotIn(gone, html)

    def test_morning_empty_message(self):
        empty = board(mode='morning', must=[], waiting=[], commitments=dict(mine=[], others=[]), meetings=dict(entries=[], unsummarized=[]))
        self.assertIn('Inbox is clear.', run_chat(empty)[1])


class Safety(unittest.TestCase):
    def test_hostile_values_cannot_break_out(self):
        _, html, _, _ = run_chat(board(must=[card(subject='x" onclick="evil()', person='<img src=x onerror=evil()>', link='https://x" onmouseover="evil()')]))
        self.assertNotIn('onclick="evil()"', html)
        self.assertNotIn('<img src=x', html)
        self.assertNotIn('onmouseover="evil()"', html)
        self.assertIn('&lt;img src=x onerror=evil()&gt;', html)

    def test_no_external_resources_or_forms(self):
        html = run_chat(board())[1]
        for bad in ('<form', '<iframe', 'src="http', "src='http", '@import'):
            self.assertNotIn(bad, html)
        self.assertFalse(re.search(r'<link[^>]+href', html))


if __name__ == '__main__':
    unittest.main()


class CommitmentRowLayout(unittest.TestCase):
    def test_the_commitment_text_keeps_a_minimum_width_and_the_status_wraps_below(self):
        css = open(os.path.join(HERE, '..', 'assets', 'chat.css'), encoding='utf-8').read()
        self.assertIn('.crow{display:flex;flex-wrap:wrap;', css)
        self.assertIn('.crow .main{flex:1 1 240px;min-width:240px}', css)
