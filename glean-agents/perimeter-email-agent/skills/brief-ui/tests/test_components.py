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
    MORNING = {'mode': 'morning', 'asOf': 'Oct 23, 2026'}

    def test_one_tile_per_section_in_board_order_each_jumping_to_its_section(self):
        l = lists(must=[card(vip=True), card(topic='renewal')], waitingYou=[card(vip=True)], waiting=[dict(daysWaiting='4', vip=True)], review=[card()])
        commit = [{'headline': 'Send the deck for Dana', 'sentence': 'You promised Dana Whitfield'}, {'headline': 'x', 'sentence': 'Bob promised you'}]
        meet = [{'title': 'Budget sync', 'notes': ['Pricing sheet for Q1']}]
        tiles = co.kpis(dict(self.MORNING, vipLine='VIP: dana | TOPIC: pricing sheet'), l, commit, meet)
        self.assertEqual([(t['label'], t['value'], t['target']) for t in tiles],
                         [('Must do today', 2, 'must'), ('Waiting on your response', 1, 'waitingYou'), ('Waiting on others', 1, 'waiting'),
                          ('Review quickly', 1, 'review'), ('Commitments', 2, 'commit'), ('Meeting prep', 1, 'meet')])
        self.assertEqual([t['tone'] for t in tiles], ['bad', 'warn', 'teal', 'green', 'plum', 'pink'])
        self.assertEqual([t['calc'] for t in tiles], ['sec:must', 'sec:waitingYou', 'sec:waiting', 'sec:review', '', ''])

    def test_every_tile_has_the_same_vip_or_topic_note_even_at_zero(self):
        l = lists(must=[card(vip=True), card(topic='renewal')], waitingYou=[card(vip=True)], review=[card()])
        commit = [{'headline': 'Send the deck for Dana', 'sentence': 'You promised Dana Whitfield'}, {'headline': 'x', 'sentence': 'Bob promised you'}]
        meet = [{'title': 'Budget sync', 'notes': ['Pricing sheet for Q1']}, {'title': 'Standup', 'notes': []}]
        tiles = co.kpis(dict(self.MORNING, vipLine='VIP: dana | TOPIC: pricing sheet'), l, commit, meet)
        self.assertEqual([t['note'] for t in tiles], ['VIP or topic: 2', 'VIP or topic: 1', 'VIP or topic: 0', 'VIP or topic: 0',
                                                      'VIP or topic: 1', 'VIP or topic: 1'])

    def test_a_hidden_section_has_no_tile_and_meeting_prep_needs_the_calendar(self):
        tiles = co.kpis(dict(self.MORNING, hide=['waiting', 'commitments']), lists(), [{'headline': 'a', 'sentence': 'b'}], None)
        self.assertEqual([t['label'] for t in tiles], ['Must do today', 'Waiting on your response', 'Review quickly'])

    def test_end_of_day_has_its_two_sections_only(self):
        l = lists(must=[card(), card(due='Oct 20, 2026 (Tue), passed')], waiting=[dict(daysWaiting='3'), dict(daysWaiting='9')])
        tiles = co.kpis({'mode': 'end-of-day', 'asOf': 'Oct 23, 2026'}, l, [{'headline': 'a', 'sentence': 'b'}], [])
        self.assertEqual([(t['label'], t['value']) for t in tiles], [('Must do overdue', 2), ('Overdue sent asks', 2)])

    def test_empty_board_is_all_zero(self):
        self.assertEqual({t['value'] for t in co.kpis(self.MORNING, lists())}, {0})

    def test_due_state_names_when_an_ask_is_due(self):
        for due, state in (('Oct 23, 2026 (Fri)', 'today'), ('Oct 16, 2026 (Fri), passed', 'overdue'), ('Oct 25, 2026 (Sun)', 'dated'),
                           ('No due date', 'none'), ('No due date (urgent)', 'none'), ('No due date (tied to: before launch)', 'none'),
                           ('Calendar off', 'none'), ('', 'none'), (None, 'none')):
            self.assertEqual(co.due_state(due, 'Oct 23, 2026'), state, due)


class Views(unittest.TestCase):
    def test_inbound_view_fields(self):
        v = co.inbound_view(card(link='https://outlook.office.com/x'), 'Oct 23, 2026')
        self.assertEqual((v['who'], v['subject'], v['ask']), ('Carol Reyes', 'Q3 numbers', 'Confirm.'))
        self.assertEqual((v['days'], v['tone']), ('7 days overdue', 'late'))
        self.assertEqual([k for k, _ in v['grid']], ['What to do', 'Sent to', 'Emails in thread'])  # action is Reply. so it becomes a sentence
        self.assertEqual(v['ask_label'], 'What you need to do')
        self.assertEqual(v['link'], 'https://outlook.office.com/x')

    def test_non_https_link_is_dropped(self):
        self.assertEqual(co.inbound_view(card(link='javascript:alert(1)'), 'Oct 23, 2026')['link'], '')
        self.assertEqual(co.waiting_view(dict(recipients='B', link='http://x')) ['link'], '')

    def test_updates_are_labelled_rows_without_empty_fields(self):
        self.assertEqual(co.inbound_view(card(more='M1', also='A1'), 'Oct 23, 2026')['updates'],
                         [('Original ask', 'Oct 15'), ('Latest update', 'Oct 16'), ('Other asks', 'M1'), ('Also waiting on', 'A1')])
        self.assertEqual(co.inbound_view(card(original='', latest='L9'), 'Oct 23, 2026')['updates'], [('Latest update', 'L9')])
        self.assertEqual(co.inbound_view(card(original='', latest=''), 'Oct 23, 2026')['updates'], [])

    def test_waiting_view(self):
        v = co.waiting_view(dict(recipients='Bob Singh', subject='Quote', daysWaiting=3, asked='Send it.', sent='Oct 20', staleness='Aging', followUp='Nudge.'))
        self.assertEqual((v['who'], v['days'], v['tone'], v['ask_label']), ('Bob Singh', 'Waiting 3 days', 'ok', 'You asked'))
        self.assertEqual([k for k, _ in v['grid']], ['Sent'])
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

    def test_how_sure_we_are_shows_only_when_confidence_is_not_high(self):
        keys = lambda c: [k for k, _ in co.inbound_view(c, 'Oct 23, 2026')['line']]
        self.assertEqual(keys(card(confidence='High')), ["Why it's here", 'Due'])
        self.assertEqual(keys(card(confidence='Medium')), ["Why it's here", 'Due', 'How sure we are'])
        self.assertEqual(co.inbound_view(card(confidence='Low'), 'Oct 23, 2026')['line'][-1], ('How sure we are', 'Low'))
        self.assertEqual(keys(card(confidence='')), ["Why it's here", 'Due'])

    def test_day_badge_says_overdue_due_today_due_later_or_no_date(self):
        badge = lambda **o: co.inbound_view(card(**o), 'Oct 23, 2026')['days']
        self.assertEqual(badge(), '7 days overdue')
        self.assertEqual(badge(due='Oct 23, 2026 (Fri)'), 'Due today')
        self.assertEqual(badge(due='Oct 24, 2026 (Sat)'), 'Due tomorrow')
        self.assertEqual(badge(due='Oct 27, 2026 (Tue)'), 'Due in 4 days')
        self.assertEqual(badge(due='No due date'), 'No due date')
        self.assertEqual(badge(due='Oct 20, 2026 (Tue)'), 'Overdue')
        self.assertEqual(badge(due='Oct 20, 2026 (Tue)', days=3), '3 days overdue')

    def test_waiting_badge_adds_overdue_in_words_and_drops_the_duplicate_cells(self):
        v = co.waiting_view(dict(recipients='Bob', daysWaiting=9, staleness='Overdue', sent='Oct 14'))
        self.assertEqual((v['days'], v['tone']), ('Waiting 9 days, overdue', 'late'))
        self.assertEqual(v['grid'], [('Sent', 'Oct 14')])
        self.assertEqual(co.waiting_view(dict(daysWaiting=1, staleness='Aging'))['days'], 'Waiting 1 day')

    def test_original_and_latest_are_left_out_when_they_say_the_same_thing(self):
        # one email in the thread: the first ask and the latest update are the same line, so showing both only repeats it
        same = dict(original='Nov 27, 2026, Alice Morgan', latest='Nov 27, 2026, Alice Morgan')
        self.assertEqual(co.inbound_view(card(**same), 'Oct 23, 2026')['updates'], [])
        self.assertEqual(co.inbound_view(card(more='M1', **same), 'Oct 23, 2026')['updates'], [('Other asks', 'M1')])
        self.assertEqual(co.inbound_view(card(original='Oct 15', latest=''), 'Oct 23, 2026')['updates'], [('Original ask', 'Oct 15')])
        self.assertEqual(co.inbound_view(card(original='A', latest=' a '), 'Oct 23, 2026')['updates'], [])

    def test_reply_becomes_a_sentence_with_the_first_name_and_every_other_type_uses_the_ask(self):
        grid = lambda action, **o: dict(co.inbound_view(card(action=action, **o), 'Oct 23, 2026')['grid'])
        self.assertEqual(grid('Reply.', person='Carol Reyes (Manager)')['What to do'], 'Reply to Carol')
        self.assertEqual(grid('reply', person='Dana Whitfield')['What to do'], 'Reply to Dana')
        # the ask is already a sentence, and the ask bar shows it, so the cell is left out instead of repeating it
        for kind in ('Review', 'Approve', 'Send', 'Decide', 'Complete', 'Attend'):
            self.assertNotIn('What to do', grid(kind, ask='Send the board slides.'))
        self.assertEqual(grid('Send the deck to Dana by noon', ask='Confirm.')['What to do'], 'Send the deck to Dana by noon')
        self.assertNotIn('What to do', grid('', ask='Confirm the budget.'))

    def test_ownership_reads_as_who_it_was_sent_to(self):
        own = lambda value: dict(co.inbound_view(card(ownership=value), 'Oct 23, 2026')['grid'])['Sent to']
        self.assertEqual((own('Owned'), own('Direct'), own('Cc'), own('Delegated')), ('You', 'You', 'You (Cc)', 'Delegated'))

    def test_commitment_headline_always_names_the_person_and_the_line_says_who_promised_whom(self):
        mine = co.commit_view(dict(who='Dana Whitfield', what='Send the revised forecast to Dana', due='Oct 24', link='https://o.example/m1'), 'mine')
        self.assertEqual((mine['headline'], mine['sentence'], mine['link']), ('Send the revised forecast to Dana', 'You promised Dana Whitfield', 'https://o.example/m1'))
        bare = co.commit_view(dict(who='Dana Whitfield', what='Send the revised forecast', due='Oct 24'), 'mine')
        self.assertEqual((bare['headline'], bare['link']), ('Send the revised forecast for Dana', ''))
        theirs = co.commit_view(dict(who='Ravi Shah', what='Approve the budget', link='http://insecure'), 'others')
        self.assertEqual((theirs['headline'], theirs['sentence'], theirs['link']), ('Ravi: Approve the budget', 'Ravi Shah promised you', ''))
        self.assertEqual(co.commit_view(dict(what='Ship it'), 'mine')['headline'], 'Ship it')
        self.assertEqual(co.commit_view(dict(what='Ship it'), 'mine')['sentence'], 'You made this promise')
        self.assertEqual(co.commit_view(dict(what='Ship it'), 'others')['sentence'], 'Promised to you')

    def test_an_ask_that_is_only_a_greeting_is_caught(self):
        for bad in ('Hi Kishan,', 'Hello team', 'Dear Kishan,', 'hey', 'Good morning Kishan,', '  Hi Kishan,  '):
            self.assertTrue(co.greeting_only(bad), bad)
        for ok in ('Send the security questionnaire answers by Friday.', 'Hi Kishan, please send the deck by noon.',
                   'Highlight the risks in the deck', 'Review the hotfix', ''):
            self.assertFalse(co.greeting_only(ok), ok)

    def test_vip_entry_matches_a_whole_name_word_only_and_topics_match_subject_or_ask(self):
        data = {'vipLine': 'VIP: dana | TOPIC: pricing sheet',
                'must': [{'person': 'Dana Whitfield (VP)', 'subject': 'Board pack'},
                         {'person': 'Danavan Roy', 'subject': 'Updated pricing sheet'}],
                'review': [{'person': 'Sam', 'subject': 'Misc', 'ask': 'Check the Pricing Sheet totals.'}],
                'waiting': [{'recipients': 'Bob Singh, Dana Whitfield', 'subject': 'Quote'}]}
        out = co.mark_vip_topics(data)
        self.assertIs(out['must'][0]['vip'], True)
        self.assertFalse(out['must'][1].get('vip'))
        self.assertEqual(out['must'][1]['topic'], 'pricing sheet')
        self.assertEqual(out['review'][0]['topic'], 'pricing sheet')
        self.assertIs(out['waiting'][0]['vip'], True)

    def test_short_topics_match_whole_words_and_vip_names_may_end_in_punctuation(self):
        out = co.mark_vip_topics({'vipLine': 'VIP: Dana (VP) | TOPIC: AI',
                                  'must': [{'person': 'Dana (VP)', 'subject': 'Training plan'}, {'person': 'Bob', 'subject': 'AI roadmap'}]})
        self.assertIs(out['must'][0]['vip'], True)
        self.assertFalse(out['must'][0].get('topic'))
        self.assertEqual(out['must'][1]['topic'], 'AI')

    def test_with_no_saved_list_the_agents_marks_stay(self):
        data = {'must': [{'person': 'Ann', 'subject': 'S', 'vip': True}]}
        self.assertIs(co.mark_vip_topics(data)['must'][0]['vip'], True)

    def test_the_saved_list_removes_vip_marks_it_does_not_support_but_keeps_topics(self):
        data = {'vipLine': 'VIP: dana | VIP: alice | TOPIC: Expense',
                'waitingYou': [{'person': 'Carol Reyes (Manager)', 'subject': 'Travel approval', 'vip': True, 'topic': 'pricing sheet'},
                               {'person': 'Alice Morgan', 'subject': 'Expense report', 'vip': False}]}
        out = co.mark_vip_topics(data)['waitingYou']
        self.assertNotIn('vip', out[0])
        self.assertEqual(out[0]['topic'], 'pricing sheet')  # a topic set by meaning stays
        self.assertIs(out[1]['vip'], True)
        self.assertEqual(out[1]['topic'], 'Expense')

    def _unused(self):
        self.assertEqual(co.mark_vip_topics({'vipLine': 'VIP: a.b | TOPIC: (x'})['vipLine'], 'VIP: a.b | TOPIC: (x')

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

    def test_commitment_and_kept_codes_have_plain_labels(self):
        rows = co.excluded_views({'excluded': [{'subject': 'Revised forecast', 'code': 'COMMIT', 'reason': 'Tracked under Commitments'},
                                               {'subject': 'Leadership deck', 'code': 'KEPT', 'reason': 'deck sent the next day'}]})
        self.assertEqual([r['label'] for r in rows], ['In Commitments', 'Promise kept or withdrawn'])

    def test_nopromise_has_a_plain_label_and_a_missing_due_reads_no_due_date(self):
        self.assertEqual(co.excluded_views({'excluded': [{'subject': 'S', 'code': 'NOPROMISE', 'reason': 'r'}]})[0]['label'], 'No real promise')
        self.assertEqual(co.commit_view({'who': 'Alice Morgan', 'what': 'Review the terms for Alice', 'due': ''}, 'mine')['due'], 'No due date')
        self.assertEqual(co.commit_view({'who': 'Alice Morgan', 'what': 'x', 'due': 'not given'}, 'mine')['due'], 'No due date')

    def test_a_row_the_gate_could_not_confirm_reads_check_it_yourself(self):
        self.assertEqual(co.excluded_views({'excluded': [{'subject': 'S', 'code': 'CHECK', 'reason': 'r'}]})[0]['label'], 'Check it yourself')

    def test_noask_and_info_share_one_label(self):
        for code in ('NOASK', 'INFO'):
            self.assertEqual(co.excluded_views({'excluded': [{'subject': 'S', 'code': code, 'reason': 'r'}]})[0]['label'], 'No ask')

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


class CardOrderTests(unittest.TestCase):
    def test_earliest_due_first_tags_break_ties_and_no_date_last(self):
        data = {'waitingYou': [dict(subject='late plain', due='Dec 9, 2026 (Wed)'), dict(subject='no date vip', due='No due date', vip=True),
                               dict(subject='soon plain', due='Dec 3, 2026 (Thu)'), dict(subject='topic later', due='Dec 8, 2026 (Tue)', topic='pricing'),
                               dict(subject='overdue plain', due='Nov 30, 2026 (Mon), passed'), dict(subject='none plain', due='No due date')]}
        got = [c['subject'] for c in co.order_cards(data)['waitingYou']]
        self.assertEqual(got, ['overdue plain', 'soon plain', 'topic later', 'late plain', 'no date vip', 'none plain'])

    def test_on_the_same_due_date_a_tagged_card_comes_first(self):
        data = {'must': [dict(subject='plain', due='Dec 2, 2026 (Wed)'), dict(subject='vip', due='Dec 2, 2026 (Wed)', vip=True)]}
        self.assertEqual([c['subject'] for c in co.order_cards(data)['must']], ['vip', 'plain'])

    def test_waiting_on_others_puts_longest_wait_first_then_tagged(self):
        data = {'waiting': [dict(subject='a', daysWaiting='1'), dict(subject='b', daysWaiting='5'), dict(subject='c', daysWaiting='1', vip=True)]}
        self.assertEqual([c['subject'] for c in co.order_cards(data)['waiting']], ['b', 'c', 'a'])

    def test_a_list_with_a_bad_card_is_left_alone(self):
        data = {'must': [dict(subject='b', due='Dec 9, 2026'), 'oops', dict(subject='a', due='Dec 1, 2026')]}
        self.assertEqual(co.order_cards(data)['must'][1], 'oops')


class JoinPeopleTests(unittest.TestCase):
    def test_a_list_of_names_becomes_plain_text(self):
        data = {'waiting': [{'recipients': ['Alice Morgan', 'Bob Singh']}], 'must': [{'person': 'Dana'}]}
        out = co.join_people(data)
        self.assertEqual(out['waiting'][0]['recipients'], 'Alice Morgan, Bob Singh')
        self.assertEqual(out['must'][0]['person'], 'Dana')


if __name__ == '__main__':
    unittest.main()
