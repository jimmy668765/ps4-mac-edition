# SPDX-License-Identifier: GPL-2.0-or-later
"""Policy tests only: simulated signing observations, not distribution acceptance."""
import contextlib
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('release_gate', ROOT / 'tools/release_gate.py')
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)


class ReleaseGateTests(unittest.TestCase):
    def run_gate(self, mode, denied=None):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            resources = root / 'Review.app/Contents/Resources'
            runtime = resources / 'runtime/stable'
            runtime.mkdir(parents=True)
            (runtime / 'shadps4').write_bytes(b'synthetic-test-runtime')
            digest = hashlib.sha256(b'synthetic-test-runtime').hexdigest()
            (resources / 'BUILD-MANIFEST.json').write_text(json.dumps({
                'version': 'synthetic', 'runtimes': {'stable': {'shadps4': digest}}}))
            accepted = dict.fromkeys(['privacy_scan', 'clean_install', 'distribution_warnings',
                                     'gameplay_save_relaunch', 'stable_core_acceptance',
                                     'licenses_and_source', 'human_release_approval'], True)
            if denied:
                accepted[denied] = False
            acceptance = root / 'acceptance.json'
            acceptance.write_text(json.dumps(accepted))
            report = root / 'report.json'
            argv = ['release_gate.py', '--app', str(root / 'Review.app'), '--report', str(report),
                    '--acceptance', str(acceptance), '--mode', mode]

            def fake_command(args):
                if '--verify' in args:
                    return subprocess.CompletedProcess(args, 0, '', '')
                return subprocess.CompletedProcess(args, 1, '', 'Signature=adhoc')

            with patch.object(sys, 'argv', argv), patch.object(gate, 'command', fake_command), \
                    contextlib.redirect_stdout(io.StringIO()), self.assertRaises(SystemExit) as exit_:
                gate.main()
            return exit_.exception.code, json.loads(report.read_text())

    def test_community_unsigned_is_not_itself_blocking(self):
        code, report = self.run_gate('community-preview')
        self.assertEqual(code, 0)
        self.assertFalse(report['distribution_observations']['developer_id_signature'])
        self.assertNotIn('developer_id_signature', report['checks'])

    def test_trusted_distribution_requires_trust_checks(self):
        code, report = self.run_gate('trusted-distribution')
        self.assertEqual(code, 2)
        self.assertIn('developer_id_signature', report['blocked_gates'])
        self.assertIn('gatekeeper_accepted', report['blocked_gates'])

    def test_community_still_requires_explicit_publication_approval(self):
        code, report = self.run_gate('community-preview', 'human_release_approval')
        self.assertEqual(code, 2)
        self.assertIn('human_review_and_publication_scope_approved', report['blocked_gates'])

    def test_community_still_requires_privacy_review(self):
        code, report = self.run_gate('community-preview', 'privacy_scan')
        self.assertEqual(code, 2)
        self.assertIn('privacy_scan_passed', report['blocked_gates'])


if __name__ == '__main__':
    unittest.main()
