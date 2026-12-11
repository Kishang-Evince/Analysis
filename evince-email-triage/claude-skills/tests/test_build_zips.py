import os
import sys
import unittest
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import build_zips  # noqa: E402


class BuildZips(unittest.TestCase):
    def test_each_zip_has_skill_md_at_top_and_no_tests(self):
        zips = build_zips.build()
        self.assertGreaterEqual(len(zips), 6)
        for z in zips:
            names = zipfile.ZipFile(z).namelist()
            self.assertIn('SKILL.md', names, z)
            self.assertFalse([n for n in names if n.startswith('tests/') or '__pycache__' in n], z)


if __name__ == '__main__':
    unittest.main()
