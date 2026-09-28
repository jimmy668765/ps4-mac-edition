#!/usr/bin/env python3
"""Configure Finder/LaunchServices data-root override on our local ad-hoc app only.

This changes bundle metadata, not emulator logic. Reapply after replacing the app
with a fresh build. Direct command-line launches must set the same environment
variable explicitly; moving this layout to another path requires reconfiguration.
"""
import argparse
from pathlib import Path
import plistlib
import subprocess


def configure(app: Path, root: Path):
    app = app.resolve(strict=True)
    if not root.is_absolute():
        raise ValueError('Data root must be absolute')
    if root.is_symlink():
        raise ValueError('Use the real data directory, not a symlink')
    if str(app) + '/' in subprocess.check_output(['/bin/ps', '-axo', 'comm='], text=True):
        raise RuntimeError('App or its core is running; refusing modification')
    info_file = app / 'Contents/Info.plist'
    before = info_file.read_bytes()
    info = plistlib.loads(before)
    if info.get('CFBundleIdentifier') != 'local.ps4mac.edition':
        raise ValueError('Not our local application')
    signature = subprocess.run(['/usr/bin/codesign', '-dvv', str(app)], capture_output=True, text=True)
    if signature.returncode or 'Signature=adhoc' not in signature.stderr:
        raise ValueError('Only local ad-hoc builds may be configured; signed distribution builds are refused')
    env = info.setdefault('LSEnvironment', {})
    env['PS4_MAC_EDITION_DATA_ROOT'] = str(root)
    try:
        info_file.write_bytes(plistlib.dumps(info, sort_keys=False))
        # Only resign the outer app. Embedded core/framework code is not rewritten.
        subprocess.run(['/usr/bin/codesign', '--force', '--sign', '-', str(app)], check=True)
        subprocess.run(['/usr/bin/codesign', '--verify', '--deep', '--strict', str(app)], check=True)
    except BaseException:
        info_file.write_bytes(before)
        subprocess.run(['/usr/bin/codesign', '--force', '--sign', '-', str(app)], check=True)
        raise


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--app', type=Path, required=True)
    p.add_argument('--data-root', type=Path, required=True)
    a = p.parse_args()
    configure(a.app, a.data_root)
    print('Configured local app data root; nested runtime unchanged')
