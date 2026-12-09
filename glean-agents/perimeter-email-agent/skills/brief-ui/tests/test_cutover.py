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
        names = ('email-brief', 'draft-writer', 'meeting-prep', 'notes-keeper', 'style-profiler',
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


if __name__ == '__main__':
    unittest.main()
