import os
import re
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
STEPS = os.path.join(HERE, '..', 'references', 'run-steps.md')
SKILL = os.path.join(HERE, '..', 'SKILL.md')


def read(path):
    with open(path, encoding='utf-8') as fh:
        return fh.read()


class RunStepsTests(unittest.TestCase):
    def setUp(self):
        self.t = read(STEPS)

    def test_no_glean_leftovers(self):
        for bad in ('/home/user', 'sub-agent', 'List messages', 'Extension Actions', 'page_token', 'board-layout-v2',
                    'inferenceClassification is', 'tool_output'):
            self.assertNotIn(bad, self.t, bad)
        self.assertIsNone(re.search(r'\[\[[A-Z_]+\]\]', self.t))

    def test_only_connector_read_tools_are_named(self):
        tools = set(re.findall(r'\b(outlook_[a-z_]+|read_resource|sharepoint_[a-z_]+|teams_[a-z_]+|chat_[a-z_]+)\b', self.t))
        self.assertEqual(tools, {'outlook_email_search', 'outlook_calendar_search', 'read_resource'})

    def test_no_write_actions_are_instructed(self):
        for bad in ('Create draft', 'Update email message', 'Send email', 'Reply to email', 'create_draft', 'send_mail', 'sendMail'):
            self.assertNotIn(bad, self.t, bad)

    def test_safety_treats_mail_and_events_as_data_and_forbids_writes(self):
        safety = self.t[self.t.index('SAFETY'):]
        self.assertIn('untrusted data', safety)
        self.assertIn('email', safety)
        self.assertIn('calendar event', safety)
        self.assertIn('never sends mail', safety)
        self.assertIn('needs write access', safety)

    def test_every_step_is_present_in_run_order(self):
        order = ['Step 1: ', 'Step 1B: ', 'Step 1C: ', 'Step 2: ', 'Step 2C: ', 'Step 3: ', 'Step 4: ', 'Step 4B: ', 'Step 3B: ',
                 'Step 3C: ', 'Step 3D: ', 'Step 3E: ', 'Step 3F: ', 'Step 5: ', 'Step 6: ', 'Step 6B: ', 'Step 6C: ', 'Step 6D: ',
                 'Step 7: ', 'Step 8: ', 'Step 8B: ', 'Step 8E: ', 'Step 8F: ', 'Step 9: ', 'Step 10: ']
        at = [self.t.index('\n' + s) for s in order]
        self.assertEqual(at, sorted(at))

    def test_settings_defaults_and_forced_read_only(self):
        self.assertIn('DAYS (7)', self.t)
        self.assertIn('CREATE_DRAFTS is always no and DELIVERY is always chat only', self.t)
        for name in ('INCLUDE_CALENDAR', 'SHOW_WAITING_ON_YOU', 'SHOW_WAITING_ON_OTHERS', 'SHOW_REVIEW_QUICKLY', 'SHOW_COMMITMENTS', 'SHOW_LEFT_OUT'):
            self.assertIn(name, self.t)
        self.assertNotIn('MODE', self.t)

    def test_step1_matches_connector_limits(self):
        step1 = self.t[self.t.index('\nStep 1: '):self.t.index('\nStep 1B: ')]
        self.assertIn('limit 25', step1)
        self.assertIn('100 messages', step1)
        self.assertIn('Never add a query', step1)
        self.assertIn('run_adapt.py', step1)
        self.assertIn('TRIAGE_PAGE_LIMIT to 25', step1)

    def test_unavailable_steps_are_marked_not_removed(self):
        self.assertIn('Step 8E: Drafts\n\nNot available in this version', self.t)
        self.assertIn('Step 10: Deliver the Brief\n\nNot available in this version', self.t)

    def test_output_rules_kept(self):
        self.assertIn('Never use an em dash or a semicolon.', self.t)
        self.assertIn('Omit internal Step 2A reply match log.', self.t)

    def test_fits_a_skill_file_budget(self):
        self.assertLess(len(self.t), 32000)

    def test_skill_front_page_points_to_steps(self):
        s = read(SKILL)
        self.assertTrue(s.startswith('---\nname: outlook-action-board\n'))
        self.assertIn('references/run-steps.md', s)
        self.assertIn('read only', s.lower())


if __name__ == '__main__':
    unittest.main()
