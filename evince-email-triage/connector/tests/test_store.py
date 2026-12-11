import os
import stat
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from board_graph_mcp import store  # noqa: E402


class Store(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old = os.environ.get('BOARD_HOME')
        os.environ['BOARD_HOME'] = os.path.join(self.tmp.name, 'home')

    def tearDown(self):
        if self.old is None:
            os.environ.pop('BOARD_HOME', None)
        else:
            os.environ['BOARD_HOME'] = self.old
        self.tmp.cleanup()

    def test_home_uses_board_home_env(self):
        self.assertEqual(str(store.home()), os.environ['BOARD_HOME'])

    def test_home_defaults_under_dot_claude(self):
        os.environ.pop('BOARD_HOME')
        self.assertTrue(str(store.home()).endswith(os.path.join('.claude', 'outlook-action-board')))

    def test_save_is_atomic_and_leaves_no_tmp_file(self):
        store.save('a.json', {'x': 1})
        self.assertEqual(store.load('a.json', None), {'x': 1})
        self.assertEqual([n for n in os.listdir(store.home()) if n.endswith('.tmp')], [])

    def test_failed_save_keeps_old_file_and_cleans_tmp(self):
        store.save('a.json', {'x': 1})
        with self.assertRaises(TypeError):
            store.save('a.json', {'x': object()})
        self.assertEqual(store.load('a.json', None), {'x': 1})
        self.assertEqual([n for n in os.listdir(store.home()) if n.endswith('.tmp')], [])

    def test_private_file_has_mode_600(self):
        store.save('t.json', {'k': 'v'}, private=True)
        mode = stat.S_IMODE(os.stat(os.path.join(store.home(), 't.json')).st_mode)
        self.assertEqual(mode, 0o600)

    def test_load_returns_default_for_missing_or_corrupt_file(self):
        self.assertEqual(store.load('none.json', {'d': 1}), {'d': 1})
        os.makedirs(store.home())
        with open(os.path.join(store.home(), 'bad.json'), 'w') as f:
            f.write('{oops')
        self.assertEqual(store.load('bad.json', []), [])


if __name__ == '__main__':
    unittest.main()
