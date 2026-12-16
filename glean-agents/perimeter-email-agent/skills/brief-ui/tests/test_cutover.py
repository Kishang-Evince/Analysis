import glob
import os
import subprocess
import sys
import unittest
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
SKILLS = os.path.abspath(os.path.join(HERE, '..', '..'))
REPO = os.path.abspath(os.path.join(SKILLS, '..'))
OLD_NAMES = ('brief-render', 'board-widget', 'render_widget', 'render_brief')


class Cutover(unittest.TestCase):
    def test_zip_has_skill_md_at_root_and_no_tests(self):
        proc = subprocess.run([sys.executable, '-I', os.path.join(SKILLS, 'build_zip.py'), 'brief-ui'], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        with zipfile.ZipFile(os.path.join(SKILLS, 'brief-ui.zip')) as z:
            names = z.namelist()
        for need in ('SKILL.md', 'scripts/render.py', 'scripts/components.py', 'references/data_schema.md', 'assets/chat.css'):
            self.assertIn(need, names)
        self.assertFalse([n for n in names if n.startswith('tests/') or '__pycache__' in n])

    def test_no_live_instruction_names_the_old_skills(self):
        live = glob.glob(os.path.join(SKILLS, '*', 'SKILL.md')) + [os.path.join(SKILLS, 'brief-builder-rules.txt'),
                                                                   os.path.join(REPO, 'specs', 'v2', 'stage-9.md'),
                                                                   os.path.join(REPO, 'prompts', 'instruction.md')]
        hits = []
        for path in live:
            with open(path, encoding='utf-8') as f:
                body = f.read()
            hits += [f'{os.path.relpath(path, REPO)}: {name}' for name in OLD_NAMES if name in body]
        self.assertEqual(hits, [])

    def test_batch_ignore_says_what_to_do_with_a_failed_number(self):
        with open(os.path.join(SKILLS, 'ignore-actions', 'SKILL.md'), encoding='utf-8') as f:
            body = f.read()
        self.assertIn('give only the numbers that were marked', body)

    def test_model_is_told_never_to_write_not_given_itself(self):
        # a model that reads "a missing value is written as not given" can misread it as its own job and
        # type the literal string into the JSON, which the script then prints as real content (seen live)
        for path in (os.path.join(SKILLS, 'brief-ui', 'references', 'data_schema.md'),
                     os.path.join(SKILLS, 'brief-ui', 'SKILL.md')):
            with open(path, encoding='utf-8') as f:
                body = f.read()
            self.assertIn('never write the literal text "not given" yourself', body.lower(), path)

    def test_model_is_told_to_put_weblink_in_the_card_link_field(self):
        # Step 1 fetches webLink for every message, but nothing told the model to copy it into a card's
        # link field, so chat's Open in Outlook button never appeared (seen live, every card, every run)
        with open(os.path.join(SKILLS, 'brief-ui', 'SKILL.md'), encoding='utf-8') as f:
            body = f.read()
        self.assertIn('webLink', body)
        self.assertIn('in link', body)

    def test_model_is_told_which_meetings_go_in_unsummarized(self):
        # data_schema.md gave only the {entries, unsummarized} shape, no rule for which meeting goes where,
        # so the model defaulted every meeting to unsummarized in chat while board-layout-v2's markdown
        # path (used for the emailed brief) kept its own explicit rule and split them correctly (seen live:
        # same run, chat showed all 5 "not summarized", the email showed 5 summarized plus the real overflow)
        with open(os.path.join(SKILLS, 'brief-ui', 'references', 'data_schema.md'), encoding='utf-8') as f:
            body = f.read()
        self.assertIn('A summarized meeting never goes in unsummarized', body)

    def test_zero_kpi_tile_is_not_clickable(self):
        # a tile's jump target (id="sec-<key>") only exists when that section has cards, so a tile at 0
        # pointed at a dead link: it looked hoverable and clickable but silently did nothing on click
        css_path = os.path.join(SKILLS, 'brief-ui', 'assets', 'chat.css')
        with open(css_path, encoding='utf-8') as f:
            body = f.read()
        self.assertIn('.kpi.zero,.kpi.nolink{pointer-events:none', body)

    def test_sub_agents_and_skills_share_one_lowercase_kebab_name_style(self):
        # one convention for every agent and skill name, so a reader never has to guess the spelling
        names = ('email-brief', 'draft-writer', 'meeting-prep', 'style-profiler',
                 'board-layout-v2', 'ignore-actions', 'triage-board', 'brief-ui')
        for name in names:
            self.assertRegex(name, r'^[a-z0-9]+(-[a-z0-9]+)*$')
        for path in glob.glob(os.path.join(SKILLS, '*', 'SKILL.md')) + [os.path.join(SKILLS, 'brief-builder-rules.txt'),
                                                                        os.path.join(REPO, 'specs', 'v2', 'stage-9.md')]:
            with open(path, encoding='utf-8') as f:
                body = f.read()
            self.assertNotIn('sub-agent Email Brief', body, path)
            self.assertNotIn('to Email Brief', body, path)
            self.assertNotIn('You are brief-builder', body, path)

    def test_the_drafts_step_lives_in_the_triage_skill_and_the_main_instruction_points_to_it(self):
        # Step 8E moved out of the main instruction to stay under Glean's 32,000 character limit, word for word
        with open(os.path.join(SKILLS, 'triage-board', 'SKILL.md'), encoding='utf-8') as f:
            skill = f.read()
        with open(os.path.join(REPO, 'specs', 'v2', 'stage-9.md'), encoding='utf-8') as f:
            main = f.read()
        self.assertIn('## Step 8E: Drafts', skill)
        for need in ('call the existing draft-writer sub-agent once', 'ITEM n | secret-no-draft', 'Draft ready in Outlook', 'Neutral style, no writing style saved.'):
            self.assertIn(need, skill)
            self.assertNotIn(need, main)
        self.assertIn('section "Step 8E: Drafts" of the skill triage-board', main)

    def test_main_instruction_keeps_vip_topics_and_style_in_agent_memory_not_the_sheet(self):
        # the VIP, topic and writing style data moved from the Excel workbook to two Glean Agent Memory files
        with open(os.path.join(REPO, 'specs', 'v2', 'stage-9.md'), encoding='utf-8') as f:
            main = f.read()
        self.assertLess(len(main), 32000)
        for gone in ('notes-keeper', 'workbook', 'Excel', 'OneDrive', 'topic cells', 'MIGRATE', 'STYLE: '):
            self.assertNotIn(gone, main)
        for need in ('/home/user/memory/vip_topics.memory', '/home/user/memory/writing_style.memory',
                     'Saved: n VIP and m TOPIC entries.', 'ASK: No VIP email addresses are saved.',
                     'meta.cleared:', 'baseline.greeting:', 'never show it'):
            self.assertIn(need, main)
        self.assertNotIn('\u2014', main)
        self.assertNotIn(';', main)

    def test_the_draft_step_reads_the_style_state_not_a_notes_keeper_answer(self):
        with open(os.path.join(SKILLS, 'triage-board', 'SKILL.md'), encoding='utf-8') as f:
            skill = f.read()
        self.assertNotIn('notes-keeper', skill)
        self.assertNotIn('STYLE: none', skill)
        self.assertIn('when the style state from Step 3F is none', skill)

    def test_style_profiler_keeps_the_writing_style_in_agent_memory_not_the_sheet(self):
        with open(os.path.join(REPO, 'specs', 'v2', 'style-profiler-subagent.md'), encoding='utf-8') as f:
            sp = f.read()
        for gone in ('workbook', 'Excel', 'OneDrive', 'Sheet0', 'Get range', 'Update range', 'List drive files',
                     'Create Excel sheet', 'AMBIGUOUS', 'MIGRATE', 'D1:E60', 'Created workbook'):
            self.assertNotIn(gone, sp)
        for need in ('/home/user/memory/writing_style.memory', 'meta.cleared:', 'baseline.greeting:',
                     'vip_topics.memory', 'Not saved: cannot read the memory file', 'NO PROFILE: say learn my writing style to build one.',
                     'Already saved.', 'Cleared by the user.', 'Saved: profile deleted.', 'Every other old row was replaced.'):
            self.assertIn(need, sp)
        self.assertNotIn('\u2014', sp)
        self.assertNotIn(';', sp)

    def test_draft_writer_reads_the_style_from_the_memory_file_not_the_sheet(self):
        with open(os.path.join(REPO, 'specs', 'v2', 'draft-writer-subagent.md'), encoding='utf-8') as f:
            dw = f.read()
        for gone in ('List drive files', 'Get range', 'Sheet0', 'workbook', 'Excel', 'D1:E60'):
            self.assertNotIn(gone, dw)
        for need in ('/home/user/memory/writing_style.memory', 'no line starts with baseline.greeting:',
                     'a line starts with meta.cleared:', 'ITEM n | drafted-neutral'):
            self.assertIn(need, dw)
        self.assertNotIn('\u2014', dw)
        self.assertNotIn(';', dw)

    def test_no_live_skill_or_instruction_names_the_removed_notes_keeper(self):
        for path in glob.glob(os.path.join(SKILLS, '*', 'SKILL.md')) + [os.path.join(REPO, 'specs', 'v2', 'stage-9.md'),
                                                                        os.path.join(REPO, 'specs', 'v2', 'style-profiler-subagent.md'),
                                                                        os.path.join(REPO, 'specs', 'v2', 'draft-writer-subagent.md')]:
            with open(path, encoding='utf-8') as f:
                self.assertNotIn('notes-keeper', f.read(), path)

    def test_the_data_guide_lists_the_real_tiles(self):
        # the guide said "Open items" for weeks after that tile was replaced
        import sys
        sys.path.insert(0, os.path.join(SKILLS, 'brief-ui', 'scripts'))
        import components as co
        lists = {k: [] for k in ('must', 'waitingYou', 'waiting', 'review')}
        labels = [t['label'] for t in co.kpis({'asOf': 'Oct 23, 2026'}, lists)]
        with open(os.path.join(SKILLS, 'brief-ui', 'references', 'data_schema.md'), encoding='utf-8') as f:
            body = f.read()
        self.assertIn('in board order, each with its count and a click to that section. ' + ', '.join(labels), body)
        self.assertNotIn('End-of-day', body)
        self.assertNotIn('Open items', body)

    def test_commitment_rows_are_told_to_carry_the_person_and_the_message_link(self):
        with open(os.path.join(SKILLS, 'brief-ui', 'references', 'data_schema.md'), encoding='utf-8') as f:
            guide = f.read()
        with open(os.path.join(REPO, 'specs', 'v2', 'stage-9.md'), encoding='utf-8') as f:
            main = f.read()
        self.assertIn('overdue (true), link', guide)
        self.assertIn("action with that person's first name", guide)
        self.assertIn('link field of each commitment row', main)

    def test_the_guide_says_what_an_ask_is_and_the_skill_says_what_to_do_with_a_greeting_refusal(self):
        with open(os.path.join(SKILLS, 'brief-ui', 'references', 'data_schema.md'), encoding='utf-8') as f:
            guide = f.read()
        with open(os.path.join(SKILLS, 'brief-ui', 'SKILL.md'), encoding='utf-8') as f:
            skill = f.read()
        self.assertIn('It is never a greeting, a sign-off or a line copied from the top of the email.', guide)
        self.assertIn('ask is a greeting', skill)

    def test_old_sources_and_zips_are_gone(self):
        # the cutover ran clean across many live sessions, so the rollback copies are no longer kept
        for name in ('brief-render', 'board-widget'):
            self.assertFalse(os.path.exists(os.path.join(SKILLS, name)), f'{name} source should be retired')
            self.assertFalse(os.path.exists(os.path.join(SKILLS, f'{name}.zip')), f'{name}.zip should be removed, cutover is final')


class FailedDraftsSayWhy(unittest.TestCase):
    def read(self, *parts):
        root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..')
        with open(os.path.join(root, *parts), encoding='utf-8') as fh:
            return fh.read()

    def test_the_draft_writer_gives_a_reason_with_failed(self):
        text = self.read('specs', 'v2', 'draft-writer-subagent.md')
        for words in ('"ITEM n | failed | reason"', 'no message matched', 'the exact error text'):
            self.assertIn(words, text)

    def test_the_main_agent_passes_the_reason_on(self):
        text = self.read('skills', 'triage-board', 'SKILL.md')
        self.assertIn('"ITEM n | failed | reason"', text)
        self.assertNotIn('For failed or a missing line, add nothing.', text)
        self.assertIn('call draft-writer once more with only those items', text)

    def test_the_chat_reply_has_no_notes(self):
        self.assertIn('and nothing else: no board content', self.read('specs', 'v2', 'stage-9.md'))


if __name__ == '__main__':
    unittest.main()
