import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, '..', 'scripts')
sys.path.insert(0, SCRIPTS)
import triage as t  # noqa: E402


def msg(mid, subject, sender, read=False, when='2026-12-09T10:00:00.000Z'):
    return {'id': mid, 'subject': subject, 'sender': sender, 'senderName': sender, 'recipients': None, 'receivedDateTime': when,
            'sentDateTime': when, 'summary': 'hi', 'isRead': read, 'webLink': 'https://o/' + mid}


def sent(mid, subject, to, when='2026-12-08T10:00:00.000Z'):
    return {'id': mid, 'subject': subject, 'sender': 'me@corp.com', 'senderName': 'Me', 'recipients': to, 'receivedDateTime': when,
            'sentDateTime': when, 'summary': 'sent', 'isRead': True, 'webLink': 'https://o/' + mid}


class RunAdaptTests(unittest.TestCase):
    def run_it(self, payload, extra_env=None):
        d = tempfile.mkdtemp()
        src = os.path.join(d, 'search.json')
        with open(src, 'w', encoding='utf-8') as fh:
            json.dump(payload, fh)
        env = dict(os.environ, TRIAGE_WORKDIR=os.path.join(d, 'work'), **(extra_env or {}))
        p = subprocess.run([sys.executable, '-I', os.path.join(SCRIPTS, 'run_adapt.py'), src], env=env, capture_output=True, text=True)
        return p, os.path.join(d, 'work')

    def test_writes_pages_that_triage_reads(self):
        p, work = self.run_it({'inbox': [[msg('a', 'Budget', 'x@a.com')]], 'sent': [[sent('s', 'Re: Budget', ['x@a.com'])]]})
        self.assertEqual(p.returncode, 0, p.stderr)
        found = []
        for name in sorted(os.listdir(work)):
            if name.startswith('mail_'):
                with open(os.path.join(work, name), encoding='utf-8') as fh:
                    t.find_messages(json.load(fh), found)
        self.assertEqual(sorted(m['id'] for m in found), ['a', 's'])
        self.assertEqual(len({m['conversationId'] for m in found}), 1)

    def test_unread_and_read_pages_are_separate_kinds(self):
        p, work = self.run_it({'inbox': [[msg('a', 'One', 'x@a.com', read=False), msg('b', 'Two', 'y@b.com', read=True)]], 'sent': []})
        self.assertEqual(p.returncode, 0, p.stderr)
        names = sorted(n for n in os.listdir(work) if n.startswith('mail_'))
        self.assertEqual(len(names), 2)

    def test_more_results_marks_folder_incomplete(self):
        p, work = self.run_it({'inbox': [[msg('a', 'One', 'x@a.com')]], 'sent': [], 'moreInbox': True},
                              {'TRIAGE_PAGE_LIMIT': '25'})
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(t.unpaged(os.path.join(work, 'mail_*.json')), [('unread', 1)])

    def test_no_more_results_not_incomplete(self):
        p, work = self.run_it({'inbox': [[msg('a', 'One', 'x@a.com')]], 'sent': []})
        self.assertEqual(t.unpaged(os.path.join(work, 'mail_*.json')), [])

    def test_stale_files_from_an_earlier_run_removed(self):
        d = tempfile.mkdtemp()
        work = os.path.join(d, 'work')
        os.makedirs(work)
        for name in ('mail_old.json', 'incomplete.json'):
            with open(os.path.join(work, name), 'w', encoding='utf-8') as fh:
                fh.write('{}')
        src = os.path.join(d, 's.json')
        with open(src, 'w', encoding='utf-8') as fh:
            json.dump({'inbox': [[msg('a', 'One', 'x@a.com')]], 'sent': []}, fh)
        subprocess.run([sys.executable, '-I', os.path.join(SCRIPTS, 'run_adapt.py'), src], env=dict(os.environ, TRIAGE_WORKDIR=work), check=True)
        self.assertNotIn('mail_old.json', os.listdir(work))
        self.assertNotIn('incomplete.json', os.listdir(work))

    def test_bad_input_exits_2(self):
        d = tempfile.mkdtemp()
        src = os.path.join(d, 'bad.json')
        with open(src, 'w', encoding='utf-8') as fh:
            fh.write('not json')
        p = subprocess.run([sys.executable, '-I', os.path.join(SCRIPTS, 'run_adapt.py'), src], env=dict(os.environ, TRIAGE_WORKDIR=d),
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)
        self.assertIn('error', p.stdout)


if __name__ == '__main__':
    unittest.main()
