import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
RENDER = os.path.join(HERE, '..', 'scripts', 'render.py')

QUOTE = '<hr style="display:inline-block"><div id="divRplyFwdMsg"><b>From:</b> Dana<br>Old quoted text</div>'


def addr(a, name=''):
    return {'emailAddress': {'address': a, 'name': name}}


def inbox(cid, sender, name, body, when='2026-12-07T12:42:00Z'):
    return {'id': 'in-' + cid, 'conversationId': cid, 'subject': 'Pricing sheet', 'from': addr(sender, name),
            'receivedDateTime': when, 'bodyPreview': body[:250], 'body': {'contentType': 'text', 'content': body}}


def draft(did, cid, to, html, subject='RE: Pricing sheet'):
    return {'id': did, 'conversationId': cid, 'subject': subject, 'isDraft': True, 'toRecipients': [addr(to)],
            'webLink': 'https://outlook.office365.com/owa/?ItemID=' + did, 'createdDateTime': '2026-12-08T03:00:00Z',
            'body': {'contentType': 'html', 'content': html}}


def board(**over):
    base = dict(asOf='Dec 8, 2026',
                must=[dict(person='Dana Whitfield', subject='Pricing sheet', ask='Send the sheet.', cid='C1', why='Direct ask.', due='No due date'),
                      dict(person='Jo Evans', subject='Venue', ask='Pick one.', cid='C2', why='Direct ask.', due='No due date')],
                waitingYou=[], review=[],
                waiting=[dict(recipients='Alice Morgan', subject='Audit evidence', daysWaiting=5, asked='Send the files.', sent='Dec 3', cid='C3',
                              staleness='Overdue', followUp='Nudge.')],
                commitments=dict(mine=[], others=[]), meetings=dict(entries=[], unsummarized=[]), notes=[], summary='ok', ignored=[], hidden=0)
    base.update(over)
    return base


MAIL = {'value': [inbox('C1', 'dana.whitfield.test@yopmail.com', 'Dana Whitfield', 'Hi Kishan,\nCan you send the pricing sheet?\nDana'),
                  {'id': 'sent-C3', 'conversationId': 'C3', 'subject': 'Audit evidence', 'from': addr('me@corp.com', 'Kishan'),
                   'toRecipients': [addr('alice.morgan.test@yopmail.com', 'Alice Morgan')],
                   'sentDateTime': '2026-12-03T05:00:00Z', 'bodyPreview': 'Hi Alice, can you send the audit files?'},
                  dict(inbox('C2', 'jo.evans.test@yopmail.com', 'Jo Evans', 'Hi, pick one venue please. Jo'), subject='Venue')]}
DRAFTS = {'value': [draft('D1', 'C1', 'dana.whitfield.test@yopmail.com', 'Hi Dana,<br>Sharing the sheet.<br><br>Regards,<br>Kishan' + QUOTE),
                    draft('D3', 'NEW', 'alice.morgan.test@yopmail.com', '<p>Hi Alice,</p><p>Any update on the files?</p>', subject='Re: Audit evidence')]}


def run(data, *extra, files=(MAIL, DRAFTS), out=True, mtimes=None, marker=None):
    d = tempfile.mkdtemp()
    for i, payload in enumerate(files):
        path = os.path.join(d, f'OUTLOOK_LIST_MESSAGES_{i}.json')
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(payload, f)
        if mtimes:
            os.utime(path, (mtimes[i], mtimes[i]))
    if marker is not None:
        with open(os.path.join(d, 'run_started'), 'w', encoding='utf-8') as f:
            f.write(marker)
    src, page = os.path.join(d, 'board.json'), os.path.join(d, 'board.html')
    with open(src, 'w', encoding='utf-8') as f:
        json.dump(data, f)
    env = dict(os.environ, BOARD_WIDGET_MAIL_GLOB=os.path.join(d, 'OUTLOOK_LIST_MESSAGES_*.json'), BOARD_WIDGET_GATE=os.path.join(d, 'no_gate.py'),
               BOARD_RUN_STARTED_FILE=os.path.join(d, 'run_started'))
    args = [src, page, '--mode', 'chat'] if out else [src]
    proc = subprocess.run([sys.executable, '-I', RENDER, *args, *extra], capture_output=True, text=True, env=env)
    html = open(page, encoding='utf-8').read() if out and os.path.exists(page) else ''
    with open(src, encoding='utf-8') as f:
        after = json.load(f)
    return proc, html, after, d


class Drafts(unittest.TestCase):
    def test_a_reply_draft_lands_on_its_card_without_the_quoted_original(self):
        proc, html, after, _ = run(board())
        self.assertEqual(proc.returncode, 0, proc.stderr)
        d = after['must'][0]['draft']
        self.assertEqual((d['id'], d['state']), ('D1', 'ready'))
        self.assertEqual(d['body'], 'Hi Dana,\nSharing the sheet.\n\nRegards,\nKishan')
        self.assertNotIn('Old quoted text', html)
        self.assertEqual(after['must'][0]['originalMail']['from'], 'Dana Whitfield')
        self.assertIn('Can you send the pricing sheet?', after['must'][0]['originalMail']['body'])

    def test_a_draft_body_that_arrives_as_a_list_of_lines_reads_as_plain_text(self):
        listed = dict(draft('D1', 'C1', 'dana.whitfield.test@yopmail.com', ''),
                      body={'contentType': 'text', 'content': ['\r', 'Hi Dana,\r', '', 'Sharing the sheet.', '', 'Regards,', 'Kishan']})
        proc, html, after, _ = run(board(), files=(MAIL, {'value': [listed]}))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(after['must'][0]['draft']['body'], 'Hi Dana,\n\nSharing the sheet.\n\nRegards,\nKishan')
        self.assertNotIn("['\\r'", html)

    def test_a_follow_up_draft_is_matched_by_subject_and_recipient(self):
        _, _, after, _ = run(board())
        self.assertEqual(after['waiting'][0]['draft']['id'], 'D3')
        self.assertEqual(after['waiting'][0]['draft']['body'], 'Hi Alice,\nAny update on the files?')
        self.assertEqual(after['waiting'][0]['originalMail']['from'], 'You')

    def test_a_reply_written_as_a_new_mail_matches_by_subject_and_the_exact_sender_address(self):
        new_mail = draft('D2', 'OTHER', 'jo.evans.test@yopmail.com', 'Hi Jo,<br>The second venue works.', subject='RE: Venue')
        _, html, after, _ = run(board(), files=(MAIL, {'value': [new_mail]}))
        self.assertEqual(after['must'][1]['draft']['id'], 'D2')
        self.assertIn('The second venue works.', html)

    def test_a_first_name_alone_is_not_a_match(self):
        other = draft('D9', 'OTHER', 'jo.someone@yopmail.com', 'Hi,<br>x', subject='RE: Venue')
        _, _, after, _ = run(board(), files=(MAIL, {'value': [other]}))
        self.assertNotIn('draft', after['must'][1])

    def test_a_draft_older_than_the_mail_it_would_answer_is_not_a_match(self):
        old = dict(draft('D8', 'OTHER', 'jo.evans.test@yopmail.com', 'Hi Jo,<br>old', subject='RE: Venue'), createdDateTime='2026-12-01T00:00:00Z')
        _, _, after, _ = run(board(), files=(MAIL, {'value': [old]}))
        self.assertNotIn('draft', after['must'][1])

    def test_a_draft_two_cards_could_own_goes_to_neither_and_is_reported(self):
        twin = dict(board()['must'][1], cid='C4')
        mail = {'value': MAIL['value'] + [dict(inbox('C4', 'jo.evans.test@yopmail.com', 'Jo Evans', 'Same subject again'), subject='Venue')]}
        both = draft('D7', 'OTHER', 'jo.evans.test@yopmail.com', 'Hi Jo,<br>x', subject='RE: Venue')
        data = board(must=board()['must'] + [twin])
        _, _, after, _ = run(data, files=(mail, {'value': [both]}))
        self.assertNotIn('draft', after['must'][1])
        self.assertNotIn('draft', after['must'][2])
        proc, _, _, _ = run(data, '--existing-drafts', files=(mail, {'value': [both]}), out=False)
        self.assertEqual(json.loads(proc.stdout.splitlines()[-1]), {'ambiguousDrafts': ['D7']})

    def test_existing_drafts_lists_every_card_and_changes_nothing(self):
        proc, _, after, _ = run(board(), '--existing-drafts', out=False)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        rows = [json.loads(x) for x in proc.stdout.splitlines()]
        self.assertEqual([(r['n'], r['hasDraft'], r['draftId'], r['how']) for r in rows[:3]],
                         [(1, True, 'D1', 'conversation'), (2, False, '', ''), (3, True, 'D3', 'subject and address')])
        self.assertEqual(rows[3], {'ambiguousDrafts': []})
        self.assertNotIn('draft', after['must'][0])

    def test_a_card_without_a_draft_gets_none_and_the_board_offers_rewrite_only_with_drafts(self):
        _, html, after, _ = run(board())
        self.assertNotIn('draft', after['must'][1])
        self.assertIn('id="redo-go"', html)
        self.assertEqual(html.count('class="dchip ready"'), 2)
        _, html, _, _ = run(board(), files=(MAIL,))
        self.assertNotIn('id="redo-go"', html)
        self.assertNotIn('Review draft', html)

    def test_a_draft_is_never_taken_for_a_mail_of_the_thread(self):
        marked = dict(DRAFTS['value'][0], categories=['Brief: Ignored'], receivedDateTime='2026-12-08T03:00:00Z')
        proc, html, after, _ = run(board(), files=(MAIL, {'value': [marked]}))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(after['must'][0]['subject'], 'Pricing sheet')
        self.assertIn('Dana Whitfield', html)

    def test_show_drafts_prints_what_a_rewrite_needs(self):
        proc, _, _, _ = run(board(), '--show-drafts', '1,2', out=False)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        rows = [json.loads(x) for x in proc.stdout.splitlines()]
        self.assertEqual(rows[0]['draftId'], 'D1')
        self.assertIn('Sharing the sheet.', rows[0]['current'])
        self.assertIn('pricing sheet', rows[0]['original'])
        self.assertEqual(rows[1], {'n': 2, 'found': False})

    def test_redo_keeps_the_new_text_even_though_the_saved_list_still_has_the_old_one(self):
        _, _, first, d = run(board())
        texts = os.path.join(d, 'redo.json')
        with open(texts, 'w', encoding='utf-8') as f:
            json.dump({'1': 'Hi Dana,\nShorter now.\n\nRegards,\nKishan', '2': 'no draft here'}, f)
        proc, html, after, _ = run(first, '--redo', texts)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn('no draft on card 2', proc.stderr)
        self.assertEqual(after['must'][0]['draft']['state'], 'rewritten')
        self.assertIn('Shorter now.', html)
        self.assertIn('class="dchip rewritten">Rewritten', html)
        _, html, again, _ = run(after)
        self.assertEqual(again['must'][0]['draft']['body'], 'Hi Dana,\nShorter now.\n\nRegards,\nKishan')

    def test_a_draft_deleted_in_outlook_leaves_its_card_and_the_saved_list_cannot_bring_it_back(self):
        _, _, first, _ = run(board())
        self.assertEqual(first['must'][0]['draft']['id'], 'D1')
        proc, html, after, _ = run(first, '--drop-drafts', '1,2')
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn('no draft on card 2', proc.stderr)
        self.assertNotIn('draft', after['must'][0])
        self.assertNotIn('originalMail', after['must'][0])
        self.assertEqual(html.count('class="dchip ready"'), 1)  # only the follow-up draft D3 is left on the board
        self.assertEqual(after['goneDrafts'], ['D1'])
        # the saved listing on disk still holds D1 (and the follow-up draft D3 on the waiting card), only D1 stays off
        _, html, again, _ = run(after)
        self.assertNotIn('draft', again['must'][0])
        self.assertEqual(again['waiting'][0]['draft']['id'], 'D3')

    def test_a_rerun_reads_only_this_runs_draft_list(self):
        # run 1 saved the mail and the draft D1 at 1000, the user deleted D1, run 2 started at 1500 and saved the mail without drafts
        _, _, after, _ = run(board(), files=(MAIL, DRAFTS, MAIL), mtimes=(1000, 1000, 2000), marker='1500')
        self.assertNotIn('draft', after['must'][0])
        self.assertNotIn('draft', after['waiting'][0])

    def test_a_marker_with_junk_text_reads_every_file(self):
        _, _, after, _ = run(board(), mtimes=(1000, 1000), marker='abc')
        self.assertEqual(after['must'][0]['draft']['id'], 'D1')

    def test_a_file_saved_in_the_second_the_run_started_is_read(self):
        _, _, after, _ = run(board(), mtimes=(1000, 1000), marker='1000.7')
        self.assertEqual(after['must'][0]['draft']['id'], 'D1')

    def test_the_review_box_has_no_send_button(self):
        _, html, _, _ = run(board())
        self.assertNotIn('data-act="send"', html)
        self.assertIn('data-act="redo" data-n="1"', html)


if __name__ == '__main__':
    unittest.main()
