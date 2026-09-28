#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Materialize pinned public upstream sources and audited patches in NEW directories."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def run(*args):
    subprocess.run([str(a) for a in args], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--core-variant', choices=('stable', 'candidate'), default='stable')
    args = parser.parse_args()
    lock = json.loads((ROOT / 'upstream.lock.json').read_text())
    jobs = []
    for component in ('core', 'qtlauncher'):
        record = lock[component]
        patch_record = record
        if component == 'core' and args.core_variant == 'candidate':
            patch_record = record['candidate']
        elif component == 'core' and 'stable' in record:
            patch_record = record['stable']
        patch_file = ROOT / patch_record['patch']
        if hashlib.sha256(patch_file.read_bytes()).hexdigest() != patch_record['patch_sha256']:
            raise SystemExit(f'Patch hash mismatch: {component}')
        target = ROOT / 'vendor' / component
        if target.exists() or target.is_symlink():
            raise SystemExit(f'Refusing to overwrite existing source: vendor/{component}')
        jobs.append((target, record, patch_file))
    for target, record, patch_file in jobs:
        target.parent.mkdir(parents=True, exist_ok=True)
        run('git', 'init', target)
        run('git', '-C', target, 'remote', 'add', 'origin', record['url'])
        run('git', '-C', target, 'fetch', '--depth', '1', 'origin', record['revision'])
        run('git', '-C', target, 'checkout', '--detach', 'FETCH_HEAD')
        run('git', '-C', target, 'submodule', 'update', '--init', '--recursive', '--depth', '1')
        run('git', '-C', target, 'apply', '--check', patch_file)
        run('git', '-C', target, 'apply', patch_file)
    print('Sources restored. This does not build, install, launch, or publish an application.')


if __name__ == '__main__':
    main()
