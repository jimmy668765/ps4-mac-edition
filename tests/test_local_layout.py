import plistlib
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from configure_local_app import configure

class LocalLayoutTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.app = Path(self.temp.name) / '中文 应用.app'
        (self.app / 'Contents').mkdir(parents=True)
        self.info = self.app / 'Contents/Info.plist'
        self.before = plistlib.dumps({'CFBundleIdentifier':'local.ps4mac.edition', 'CFBundleShortVersionString':'0.1.2'})
        self.info.write_bytes(self.before)
        self.root = Path(self.temp.name) / '模拟器数据'
        self.ps = patch('configure_local_app.subprocess.check_output', return_value='').start()
        self.run = patch('configure_local_app.subprocess.run', return_value=subprocess.CompletedProcess([],0,stderr='Signature=adhoc')).start()
        self.addCleanup(patch.stopall)
        self.addCleanup(self.temp.cleanup)
    def test_data_root_and_version(self):
        configure(self.app,self.root)
        info=plistlib.loads(self.info.read_bytes())
        self.assertEqual(info['LSEnvironment']['PS4_MAC_EDITION_DATA_ROOT'],str(self.root))
        self.assertEqual(info['CFBundleShortVersionString'],'0.1.2')
        self.assertFalse(self.root.exists())
    def test_live_app_refused(self):
        self.ps.return_value=str(self.app.resolve())+'/Contents/MacOS/shadPS4QtLauncher'
        with self.assertRaises(RuntimeError):configure(self.app,self.root)
        self.assertEqual(self.info.read_bytes(),self.before)
    def test_signed_distribution_refused(self):
        self.run.return_value=subprocess.CompletedProcess([],0,stderr='Authority=Developer ID Application')
        with self.assertRaises(ValueError):configure(self.app,self.root)
        self.assertEqual(self.info.read_bytes(),self.before)
    def test_relative_root_refused(self):
        with self.assertRaises(ValueError):configure(self.app,Path('relative'))
    def test_sign_failure_restores_metadata(self):
        self.run.side_effect=[subprocess.CompletedProcess([],0,stderr='Signature=adhoc'),subprocess.CalledProcessError(1,['codesign']),subprocess.CompletedProcess([],0)]
        with self.assertRaises(subprocess.CalledProcessError):configure(self.app,self.root)
        self.assertEqual(self.info.read_bytes(),self.before)

if __name__=='__main__': unittest.main()
