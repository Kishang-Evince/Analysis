import datetime
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'scripts'))
import components as co  # noqa: E402


def card(**over):
    base = dict(person='Carol Reyes', subject='Q3 numbers', ask='Confirm.', action='Reply.', confidence='High',
                ownership='Direct', messages='1', why='Direct ask.', due='Oct 16, 2026 (Fri), passed',
                original='Oct 15', latest='Oct 16')
    base.update(over)
    return base


def lists(**over):
    base = dict(must=[], waitingYou=[], waiting=[], review=[])
    base.update(over)
    return base


def kv(tiles):
    return {t['label']: t['value'] for t in tiles}


class Kpis(unittest.TestCase):
    def test_end_of_day_tiles_count_the_sections(self):
        l = lists(must=[card(), card(due='Oct 20, 2026 (Tue), passed')], waiting=[dict(daysWaiting='3'), dict(daysWaiting='9')])
        tiles = co.kpis({'mode': 'end-of-day', 'asOf': 'Oct 23, 2026'}, l)
        self.assertEqual(list(kv(tiles)), ['Must do overdue', 'Overdue sent asks', 'Oldest overdue', 'Longest wait'])
        self.assertEqual(kv(tiles), {'Must do overdue': 2, 'Overdue sent asks': 2, 'Oldest overdue': 7, 'Longest wait': 9})

    def test_morning_tiles_are_must_do_vip_waiting_and_oldest(self):
        l = lists(must=[card(vip=True), card(topic='renewal')], waitingYou=[card(vip=True)], waiting=[dict(daysWaiting='1', vip=True)],
                  review=[card()])
        tiles = co.kpis({'mode': 'morning', 'asOf': 'Oct 23, 2026'}, l)
        self.assertEqual(list(kv(tiles)), ['Must do today', 'VIP and topic items', 'Waiting on others', 'Oldest overdue'])
        self.assertEqual(kv(tiles), {'Must do today': 2, 'VIP and topic items': 4, 'Waiting on others': 1, 'Oldest overdue': 7})
        by = {t['label']: t for t in tiles}
        self.assertEqual((by['VIP and topic items']['calc'], by['VIP and topic items']['target']), ('vip:1', 'must'))

    def test_vip_tile_points_at_the_first_section_that_holds_a_vip_or_topic_card(self):
        meta = {'mode': 'morning', 'asOf': 'Oct 23, 2026'}
        by = {t['label']: t for t in co.kpis(meta, lists(waitingYou=[card(vip=True)], review=[card(topic='x')]))}
        self.assertEqual(by['VIP and topic items']['target'], 'waitingYou')
        by = {t['label']: t for t in co.kpis(meta, lists(review=[card(topic='x')]))}
        self.assertEqual(by['VIP and topic items']['target'], 'review')
        by = {t['label']: t for t in co.kpis(meta, lists())}
        self.assertEqual((by['VIP and topic items']['value'], by['VIP and topic items']['target']), (0, 'must'))

    def test_due_state_names_when_an_ask_is_due(self):
        for due, state in (('Oct 23, 2026 (Fri)', 'today'), ('Oct 16, 2026 (Fri), passed', 'overdue'), ('Oct 25, 2026 (Sun)', 'dated'),
                           ('No due date', 'none'), ('No due date (urgent)', 'none'), ('No due date (tied to: before launch)', 'none'),
                           ('Calendar off', 'none'), ('', 'none'), (None, 'none')):
            self.assertEqual(co.due_state(due, 'Oct 23, 2026'), state, due)

    def test_units_tones_and_targets(self):
        tiles = co.kpis({'mode': 'end-of-day', 'asOf': 'Oct 23, 2026'}, lists(must=[card()]))
        by = {t['label']: t for t in tiles}
        self.assertEqual(by['Oldest overdue']['unit'], 'days')
        self.assertEqual(by['Must do overdue']['target'], 'must')
        self.assertEqual(by['Longest wait']['target'], 'waiting')

    def test_explicit_days_wins_over_due_text(self):
        tiles = co.kpis({'mode': 'morning', 'asOf': 'Oct 23, 2026'}, lists(must=[card(days=12)]))
        self.assertEqual(kv(tiles)['Oldest overdue'], 12)

    def test_empty_board_is_all_zero(self):
        self.assertEqual(set(kv(co.kpis({'mode': 'morning', 'asOf': 'Oct 23, 2026'}, lists())).values()), {0})


class Views(unittest.TestCase):
    def test_inbound_view_fields(self):
        v = co.inbound_view(card(link='https://outlook.office.com/x'), 'Oct 23, 2026')
        self.assertEqual((v['who'], v['subject'], v['ask']), ('Carol Reyes', 'Q3 numbers', 'Confirm.'))
        self.assertEqual((v['days'], v['tone']), ('7 days', 'late'))
        self.assertEqual([k for k, _ in v['grid']], ['Action', 'Confidence', 'Ownership', 'Messages'])
        self.assertEqual(v['link'], 'https://outlook.office.com/x')

    def test_non_https_link_is_dropped(self):
        self.assertEqual(co.inbound_view(card(link='javascript:alert(1)'), 'Oct 23, 2026')['link'], '')
        self.assertEqual(co.waiting_view(dict(recipients='B', link='http://x')) ['link'], '')

    def test_updates_are_labelled_rows_without_empty_fields(self):
        self.assertEqual(co.inbound_view(card(more='M1', also='A1'), 'Oct 23, 2026')['updates'],
                         [('Original', 'Oct 15'), ('Latest', 'Oct 16'), ('More', 'M1'), ('Also', 'A1')])
        self.assertEqual(co.inbound_view(card(original='', latest='L9'), 'Oct 23, 2026')['updates'], [('Latest', 'L9')])
        self.assertEqual(co.inbound_view(card(original='', latest=''), 'Oct 23, 2026')['updates'], [])

    def test_waiting_view(self):
        v = co.waiting_view(dict(recipients='Bob Singh', subject='Quote', daysWaiting=3, asked='Send it.', sent='Oct 20', staleness='Aging', followUp='Nudge.'))
        self.assertEqual((v['who'], v['days'], v['tone'], v['ask_label']), ('Bob Singh', '3 days', 'ok', 'You asked'))
        self.assertEqual([co.waiting_view(dict(daysWaiting=n))['tone'] for n in (3, 4, 7, 8)], ['ok', 'mid', 'mid', 'late'])
        self.assertIn(('Follow-up', 'Nudge.'), v['line'])

    def test_commitment_and_meeting_views_have_no_markdown(self):
        r = co.commit_view(dict(who='Dan Lee', what='**Ship** the deck', due='Oct 24', status='Open', overdue=True), 'mine')
        self.assertEqual((r['what'], r['badge'], r['overdue']), ('Ship the deck', 'DL', True))
        m = co.meeting_views({'entries': ['Weekly sync, 10am\n- **open** point'], 'unsummarized': ['Standup, 9am']})
        self.assertEqual((m[0]['title'], m[0]['time'], m[0]['notes']), ('Weekly sync', '10am', ['open point']))
        self.assertTrue(m[1]['pending'])

    def test_meeting_link_line_becomes_the_card_link_and_is_not_a_note(self):
        m = co.meeting_views({'entries': ['Weekly sync, 10am\n- open point\nLink: https://outlook.office.com/mail/t1',
                                          'Standup, 9am\nLink: javascript:x', 'Retro, 4pm\n- note'], 'unsummarized': []})
        self.assertEqual((m[0]['link'], m[0]['notes']), ('https://outlook.office.com/mail/t1', ['open point']))
        self.assertEqual((m[1]['link'], m[1]['notes']), ('', []))
        self.assertEqual(m[2]['link'], '')

    def test_vip_pills_split_on_bar(self):
        self.assertEqual(co.vip_pills('VIP: dana | VIP: alice'), ['VIP: dana', 'VIP: alice'])
        self.assertEqual(co.vip_pills(''), [])

    def test_highlight_points_split_on_sentences(self):
        self.assertEqual(co.highlight_points('VIP: Dana Whitfield, 2 items. Topic renewal: 1 item.'),
                          ['VIP: Dana Whitfield, 2 items', 'Topic renewal: 1 item'])
        self.assertEqual(co.highlight_points(''), [])
        self.assertEqual(co.highlight_points('One highlight only.'), ['One highlight only'])

    def test_vip_pills_split_without_bar_separators(self):
        # the agent sometimes writes the entries run together with no " | " between them
        self.assertEqual(co.vip_pills('VIP: dana VIP: alice TOPIC: pricing sheet TOPIC: Expense'),
                          ['VIP: dana', 'VIP: alice', 'TOPIC: pricing sheet', 'TOPIC: Expense'])
        self.assertEqual(co.vip_pills('VIP: dana | TOPIC: Expense'), ['VIP: dana', 'TOPIC: Expense'])
        self.assertEqual(co.vip_pills('VIP: dana'), ['VIP: dana'])


class Excluded(unittest.TestCase):
    def test_views_label_the_codes_and_keep_only_https_links(self):
        rows = co.excluded_views({'excluded': [{'subject': 'Newsletter', 'from': 'news@x.com', 'code': 'INFO', 'reason': 'newsletter with no ask', 'link': 'https://o.example/news'},
          {'subject': 'Old ask', 'from': 'a@x.com', 'code': 'IGNORED', 'reason': 'Ignored earlier', 'link': ''}] + [{'subject': 'Odd', 'code': 'DUP', 'reason': 'twin', 'link': 'javascript:x'}, 'junk']})
        self.assertEqual([(r['subject'], r['label'], r['link']) for r in rows],
                         [('Newsletter', 'No ask', 'https://o.example/news'), ('Old ask', 'Ignored', ''), ('Odd', 'Duplicate', '')])
        self.assertEqual(rows[0]['reason'], 'newsletter with no ask')

    def test_a_board_without_the_list_gives_nothing(self):
        self.assertEqual(co.excluded_views({}), [])
        self.assertEqual(co.excluded_views({'excluded': 'x'}), [])


class Helpers(unittest.TestCase):
    def test_today_str_matches_the_board_date_form(self):
        d = datetime.date.today()
        self.assertEqual(co.today_str(), f'{d.strftime("%b")} {d.day}, {d.year}')

    def test_check_rejects_weekly(self):
        with self.assertRaises(co.StructuralError):
            co.check({'mode': 'weekly'})

    def test_escape_and_not_given(self):
        self.assertEqual(co.esc('<a & "b">'), '&lt;a &amp; &quot;b&quot;&gt;')
        self.assertEqual(co.esc(''), 'not given')


if __name__ == '__main__':
    unittest.main()
