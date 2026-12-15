import html
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'scripts'))
RENDER = os.path.join(HERE, '..', 'scripts', 'render.py')

import phases_ui  # noqa: E402


def board():
    return dict(
        asOf='Dec 11, 2026', vipLine='VIP: dana | TOPIC: pricing sheet',
        must=[dict(person='Alice Morgan', subject='Audit evidence', vip=True, ask='Send the audit pack.', action='Reply', confidence='High',
                   ownership='Owned', messages=3, why='Past deadline.', due='Dec 9, 2026 (Wed), passed', original='Dec 3, Alice',
                   latest='Dec 10, Alice', more='Also the vendor list.', link='https://outlook.office.com/x', cid='c1'),
              dict(person='Bob Singh', subject='PO 4471', ask='Approve PO 4471.', action='Approve', confidence='High', ownership='Owned',
                   messages=1, why='Budget owner asked.', due='Dec 11, 2026 (Fri)', original='o', latest='l', link='https://outlook.office.com/y', cid='c2')],
        waitingYou=[], review=[],
        waiting=[dict(recipients='Micah', subject='Feedback', daysWaiting=5, asked='Share the details.', sent='Dec 6, 2026',
                      staleness='Getting stale', followUp='Nudge Monday', responses='Replied: none.', link='https://outlook.office.com/z', cid='w1')],
        commitments=dict(mine=[dict(who='Bob Singh', what='Get back on the budget', due='Dec 12, 2026', status='Open', overdue=False, cid='m1')], others=[]),
        meetings=dict(entries=['Project sync, Dec 14, 2026, 3:00 PM UTC\nRelated: feedback thread.'], unsummarized=[]),
        summary='Inbound: 13 emails excluded.')


def text_of(page):
    t = re.sub(r'<style.*?</style>|<script.*?</script>', ' ', page, flags=re.S)
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', t)))


class PhasesDesign(unittest.TestCase):
    def test_every_value_is_on_the_page(self):
        b = board()
        t = text_of(phases_ui.render(b))
        values = []

        def walk(o):
            if isinstance(o, dict):
                for k, v in o.items():
                    if k not in ('cid', 'overdue', 'vip', 'link'):
                        walk(v)
            elif isinstance(o, list):
                for x in o:
                    walk(x)
            elif isinstance(o, str) and o:
                values.append(o.split('\n')[0])
        walk(b)
        self.assertEqual([v for v in values if v not in t], [])
        page = phases_ui.render(b)
        for card in b['must'] + b['waiting']:
            self.assertIn(f'href="{card["link"]}"', page)

    def test_six_pills_each_have_a_section(self):
        page = phases_ui.render(board())
        ids = set(re.findall(r'id="([^"]+)"', page))
        targets = re.findall(r'class="kp" href="#([^"]+)"', page)
        self.assertEqual(len(targets), 6)
        self.assertEqual([x for x in targets if x not in ids], [])

    def test_titles_match_between_pills_and_sections(self):
        page = phases_ui.render(board())
        for title in ('Must do today', 'Awaiting you', 'Waiting on others', 'Review quickly', 'Commitments', 'Meeting prep'):
            self.assertGreaterEqual(page.count(title), 2, title)

    def test_today_comes_from_as_of_not_a_fixed_date(self):
        b = board()
        b['asOf'] = 'Jan 5, 2027'
        b['must'][1]['due'] = 'Jan 5, 2027 (Tue)'
        self.assertIn('1 today', text_of(phases_ui.render(b)))

    def test_arrow_button_has_a_label_and_no_text_link(self):
        page = phases_ui.render(board())
        self.assertNotIn('Open in Outlook &rarr;', page)
        self.assertIn('aria-label="Open in Outlook"', page)

    def test_values_are_escaped(self):
        b = board()
        b['must'][0]['ask'] = '<script>alert(1)</script>'
        self.assertNotIn('<script>alert(1)</script>', phases_ui.render(b))

    def test_render_py_design_flag_writes_the_phases_page(self):
        with tempfile.TemporaryDirectory() as d:
            src = os.path.join(d, 'board.json')
            out = os.path.join(d, 'out.html')
            with open(src, 'w', encoding='utf-8') as f:
                json.dump(board(), f)
            r = subprocess.run([sys.executable, RENDER, src, out, '--mode', 'chat', '--view-only', '--design', 'phases'],
                               capture_output=True, text=True, env=dict(os.environ, TRIAGE_WORKDIR=d))
            self.assertEqual(r.returncode, 0, r.stderr)
            with open(out, encoding='utf-8') as f:
                page = f.read()
            self.assertIn('class="kp"', page)
            self.assertIn('View only', page)

    def test_default_output_has_none_of_the_interactive_parts(self):
        b = board()
        b['ignored'] = [{'n': 1, 'subject': 'Old thread', 'cards': []}]
        page = phases_ui.render(b)
        for part in ('class="pick"', 'igbar', 'data-undo', 'X-Board-Token', 'Ignore hides cards'):
            self.assertNotIn(part, page, part)
        self.assertIn('View only', page)

    def test_interactive_has_one_checkbox_per_card(self):
        page = phases_ui.render(board(), interactive=True, token='t', rev='r')
        self.assertEqual(len(re.findall(r'class="pick"', page)), 3)

    def test_interactive_lists_ignored_rows_with_undo(self):
        b = board()
        b['ignored'] = [{'n': 1, 'subject': 'Old thread', 'cards': [{'section': 'must', 'index': 0, 'card': {}}]}]
        page = phases_ui.render(b, interactive=True, token='t', rev='r')
        self.assertIn('Old thread', text_of(page))
        self.assertEqual(len(re.findall(r'data-undo="1"', page)), 1)

    def test_interactive_embeds_token_and_rev_escaped(self):
        page = phases_ui.render(board(), interactive=True, token='a</script>b', rev='r1')
        self.assertNotIn('a</script>b', page)
        self.assertIn('a\\u003c/script>b', page)
        self.assertIn('"r1"', page)

    def test_interactive_script_sends_the_token_header(self):
        page = phases_ui.render(board(), interactive=True, token='t', rev='r')
        self.assertIn('X-Board-Token', page)

    def test_undo_button_names_its_subject(self):
        b = board()
        b['ignored'] = [{'n': 1, 'subject': 'Old thread', 'cards': []}]
        page = phases_ui.render(b, interactive=True, token='t', rev='r')
        self.assertIn('aria-label="Undo ignoring Old thread"', page)

    def test_interactive_script_explains_stale_and_unreadable_replies(self):
        page = phases_ui.render(board(), interactive=True, token='t', rev='r')
        self.assertIn('The board changed, reloading', page)
        self.assertIn('unexpected reply', page)

    def test_left_out_is_a_closed_collapsible_list(self):
        b = board()
        b['excluded'] = [{'subject': 'Zoom promo', 'from': 'teamzoom@e.zoom.us', 'code': 'INFO', 'reason': 'promotion, no ask', 'link': 'https://outlook.office.com/z'}]
        page = phases_ui.render(b)
        self.assertRegex(page, r'<details class="left"(?! open)')
        t = text_of(page)
        for part in ('Left out of this brief (1)', 'Zoom promo', 'teamzoom@e.zoom.us', 'promotion, no ask'):
            self.assertIn(part, t)

    def test_interactive_has_drafts_section_with_create_button(self):
        page = phases_ui.render(board(), interactive=True, token='t', rev='r')
        self.assertIn('class="drafts"', page)
        self.assertIn('id="draft-create"', page)

    def test_drafts_section_shows_saved_drafts_with_revise_and_copy_buttons(self):
        b = board()
        b['drafts'] = [{'messageId': 'm1', 'subject': 'Re: Audit evidence', 'body': '<p>Here is the pack.</p>', 'revised': '2026-12-11T14:30:00'}]
        page = phases_ui.render(b, interactive=True, token='t', rev='r')
        t = text_of(page)
        self.assertIn('Re: Audit evidence', t)
        self.assertIn('class="draft-revise"', page)
        self.assertIn('class="draft-copy"', page)
        self.assertIn('href="https://outlook.office.com/z"', page)

    def test_left_out_is_absent_when_nothing_was_left_out(self):
        self.assertNotIn('class="left"', phases_ui.render(board()))

    def test_left_out_ignores_non_https_links(self):
        b = board()
        b['excluded'] = [{'subject': 'x', 'from': 'a@b.c', 'code': 'INFO', 'reason': 'r', 'link': 'javascript:alert(1)'}]
        self.assertNotIn('javascript:', phases_ui.render(b))

    def test_ignored_section_is_collapsible_and_titled_ignored(self):
        b = board()
        b['ignored'] = [{'n': 1, 'subject': 'Old thread', 'cards': [{}]}]
        page = phases_ui.render(b, interactive=True, token='t', rev='r')
        self.assertIn('<details class="ignored" open', page)
        self.assertIn('Ignored (1)', text_of(page))

    def test_page_without_the_server_lists_ignored_rows_but_has_no_undo(self):
        b = board()
        b['ignored'] = [{'n': 1, 'subject': 'Old thread', 'cards': [{}]}]
        page = phases_ui.render(b)
        self.assertIn('Old thread', text_of(page))
        self.assertNotIn('data-undo', page)

    def test_interactive_note_says_ignore_only_hides(self):
        t = text_of(phases_ui.render(board(), interactive=True, token='t', rev='r'))
        self.assertIn('Ignore hides cards on this board only', t)
        self.assertNotIn('View only', t)


if __name__ == '__main__':
    unittest.main()
