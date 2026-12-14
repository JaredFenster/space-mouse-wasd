"""Install only into disposable user profiles, never a Fusion build folder."""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


@unittest.skipUnless(sys.platform == 'win32', 'Windows batch installer')
class AddinInstaller(unittest.TestCase):
    def install(self, existing=()):
        with tempfile.TemporaryDirectory(prefix='smw-installer-') as tmp:
            # Spaces, parentheses, and ampersands exercise command quoting.
            profile = Path(tmp) / 'User (test) & profile'
            profile.mkdir()
            for product in existing:
                (profile / 'Autodesk' / product / 'API').mkdir(parents=True)
            env = dict(os.environ, APPDATA=str(profile))
            result = subprocess.run(
                ['cmd.exe', '/d', '/c', str(REPO / 'install_addin.bat'), '--no-pause'],
                env=env, capture_output=True, text=True, timeout=15)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            product = ('Autodesk Fusion 360' if existing == ('Autodesk Fusion 360',)
                       else 'Autodesk Fusion')
            dest = profile / 'Autodesk' / product / 'API' / 'AddIns' / 'SpaceMouseWASD'
            for name in ('SpaceMouseWASD.py', 'SpaceMouseWASD.manifest'):
                self.assertEqual((dest / name).read_bytes(),
                                 (REPO / 'addin' / 'SpaceMouseWASD' / name).read_bytes())
            self.assertIn(str(dest), result.stdout)
            self.assertIn('survives Fusion updates', result.stdout)
            self.assertEqual(len(list(profile.rglob('SpaceMouseWASD.manifest'))), 1)

    def test_fresh_user_profile(self):
        self.install()

    def test_current_fusion_profile(self):
        self.install(('Autodesk Fusion',))

    def test_existing_fusion_360_profile(self):
        self.install(('Autodesk Fusion 360',))

    def test_current_profile_wins_when_both_exist(self):
        self.install(('Autodesk Fusion', 'Autodesk Fusion 360'))


if __name__ == '__main__':
    unittest.main()
