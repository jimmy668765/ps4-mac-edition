#!/usr/bin/env python3
"""Native CLI lifecycle tests, not visual/gameplay acceptance. Uses fresh temporary data."""
# SPDX-License-Identifier: GPL-2.0-or-later
import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--app', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args(); app = args.app.resolve(); results = []
    try:
        with tempfile.TemporaryDirectory(prefix='ps4mac-qa-') as temp:
            base = Path(temp); data = base / '数据 隔离'
            env = os.environ.copy()
            for name in ('DYLD_LIBRARY_PATH', 'DYLD_FRAMEWORK_PATH', 'DYLD_INSERT_LIBRARIES', 'QT_PLUGIN_PATH'):
                env.pop(name, None)
            # Shipping app intentionally contains Cocoa, not a developer-only offscreen plugin.
            env.update(QT_QPA_PLATFORM='cocoa', PS4_MAC_EDITION_DATA_ROOT=str(data))
            def check(name, executable, options, expected):
                result = subprocess.run([str(executable), *options], cwd='/', env=env,
                                        capture_output=True, text=True, timeout=30)
                ok = result.returncode == expected
                results.append({'case': name, 'exit_code': result.returncode, 'passed': ok})
                assert ok, f'{name}: exit {result.returncode}, expected {expected}'
            exe = app / 'Contents/MacOS/shadPS4QtLauncher'
            check('cold-profile-help-and-clean-exit', exe, ['--help'], 0)
            versions = json.loads((data / 'launcher/versions.json').read_text())
            assert versions and all(Path(v['path']).is_file() for v in versions)
            results.append({'case': 'bundled-core-registration', 'passed': True, 'count': len(versions)})
            moved = base / '中文 空格 (移动)' / 'PS4 Mac Edition.app'
            moved.parent.mkdir()
            subprocess.run(['/usr/bin/ditto', str(app), str(moved)], check=True)
            check('relocated-app-help-and-clean-exit', moved / 'Contents/MacOS/shadPS4QtLauncher', ['--help'], 0)
            versions = json.loads((data / 'launcher/versions.json').read_text())
            assert all(str(moved) in v['path'] for v in versions)
            results.append({'case': 'relocation-repairs-core-paths', 'passed': True})
            invalid = base / 'not-executable'; invalid.write_text('synthetic fixture\n'); invalid.chmod(0o600)
            check('failed-core-has-error-exit-status', exe, ['-e', str(invalid)], 1)
            assert not (app / 'user').exists()
            results.append({'case': 'no-data-written-inside-app', 'passed': True})
    finally:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(results, ensure_ascii=False, indent=2))
        print(json.dumps(results, ensure_ascii=False, indent=2))

if __name__ == '__main__': main()
