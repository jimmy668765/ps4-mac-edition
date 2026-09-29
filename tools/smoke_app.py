#!/usr/bin/env python3
"""Native CLI lifecycle tests, not visual/gameplay acceptance. Uses fresh temporary data."""
# SPDX-License-Identifier: GPL-2.0-or-later
import argparse
import json
import os
import re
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
            assert len(versions) == 1 and versions[0]['codename'] == 'bundled'
            assert Path(versions[0]['path']).is_file()
            results.append({'case': 'single-integrated-core-registration', 'passed': True, 'count': len(versions)})
            # Seed real legacy edition records plus a user-managed external record.
            registry = data / 'launcher/versions.json'
            ini = data / 'launcher/qt_ui.ini'
            old_path = str(app / 'Contents/Resources/runtime/stable/shadps4')
            registry.write_text(json.dumps([
                dict(name='内置稳定核心 · v1', codename='stable', path=old_path, date='', type=2),
                dict(name='候选核心 · 尚未验收', codename='candidate', path=str(app / 'Contents/Resources/runtime/candidate/shadps4'), date='', type=2),
                dict(name='User external fixture', codename='external', path='/usr/bin/true', date='', type=2)]))
            text, count = re.subn(r'^versionSelected=.*$', 'versionSelected='+old_path, ini.read_text(), flags=re.M)
            assert count == 1; ini.write_text(text)
            check('legacy-core-settings-upgrade', exe, ['--help'], 0)
            versions = json.loads(registry.read_text())
            assert {v['codename'] for v in versions} == {'bundled', 'external'}
            assert '/runtime/bundled/shadps4' in ini.read_text()
            results.append({'case': 'legacy-entries-removed-external-preserved', 'passed': True})
            moved = base / '中文 空格 (移动)' / 'PS4 Mac Edition.app'
            moved.parent.mkdir()
            subprocess.run(['/usr/bin/ditto', str(app), str(moved)], check=True)
            check('relocated-app-help-and-clean-exit', moved / 'Contents/MacOS/shadPS4QtLauncher', ['--help'], 0)
            versions = json.loads((data / 'launcher/versions.json').read_text())
            assert all(str(moved) in v['path'] for v in versions if v['codename'] == 'bundled')
            assert next(v['path'] for v in versions if v['codename'] == 'external') == '/usr/bin/true'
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
