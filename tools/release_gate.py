#!/usr/bin/env python3
"""Read-only release checks. This tool never signs, notarizes, publishes or changes security."""
# SPDX-License-Identifier: GPL-2.0-or-later
import argparse
import hashlib
import json
from pathlib import Path
import subprocess


def command(args):
    return subprocess.run(args, capture_output=True, text=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--app', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--acceptance', type=Path)
    parser.add_argument('--mode', choices=('community-preview', 'trusted-distribution'),
                        default='community-preview')
    args = parser.parse_args(); app = args.app.resolve()
    manifest = json.loads((app / 'Contents/Resources/BUILD-MANIFEST.json').read_text())
    hashes_ok = True
    for slot, files in manifest['runtimes'].items():
        for name, expected in files.items():
            with (app / 'Contents/Resources/runtime' / slot / name).open('rb') as f:
                hashes_ok &= hashlib.file_digest(f, 'sha256').hexdigest() == expected
    signature = command(['/usr/bin/codesign', '--verify', '--deep', '--strict', str(app)])
    detail = command(['/usr/bin/codesign', '-dv', '--verbose=4', str(app)])
    gatekeeper = command(['/usr/sbin/spctl', '--assess', '--type', 'execute', str(app)])
    staple = command(['/usr/bin/xcrun', 'stapler', 'validate', str(app)])
    acceptance = json.loads(args.acceptance.read_text()) if args.acceptance else {}
    distribution_observations = {
        'developer_id_signature': 'Authority=Developer ID Application:' in detail.stderr,
        'gatekeeper_accepted': gatekeeper.returncode == 0,
        'notarization_ticket_stapled': staple.returncode == 0,
    }
    checks = {
        'runtime_hashes_match': bool(hashes_ok),
        'signature_integrity': signature.returncode == 0,
        'privacy_scan_passed': acceptance.get('privacy_scan') is True,
        'clean_environment_installation_accepted': acceptance.get('clean_install') is True,
        'distribution_warnings_documented': acceptance.get('distribution_warnings') is True,
        'new_app_gameplay_save_relaunch_accepted': acceptance.get('gameplay_save_relaunch') is True,
        'candidate_core_accepted_if_shipped_as_stable': acceptance.get('stable_core_acceptance') is True,
        'licenses_and_corresponding_source_closed': acceptance.get('licenses_and_source') is True,
        'human_review_and_publication_scope_approved': acceptance.get('human_release_approval') is True,
    }
    if args.mode == 'trusted-distribution':
        checks.update(distribution_observations)
    result = {'version': manifest['version'], 'mode': args.mode,
              'public_release_ready': all(checks.values()),
              'distribution_observations': distribution_observations,
              'checks': checks, 'blocked_gates': [k for k,v in checks.items() if not v],
              'actions_performed': 'read-only; no security changes, signing, account login or upload'}
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(result, ensure_ascii=False, indent=2))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    raise SystemExit(0 if result['public_release_ready'] else 2)


if __name__ == '__main__': main()
