#!/usr/bin/env python3
"""Build a self-contained local test app; never publish, notarize or copy user data."""
# SPDX-License-Identifier: GPL-2.0-or-later
import argparse
import hashlib
import json
import plistlib
import re
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
RUNTIME_FILES = ('shadps4', 'libvulkan.dylib', 'libvulkan_kosmickrisp.dylib', 'kosmickrisp_mesa_icd.json')


def run(*args):
    return subprocess.run([str(x) for x in args], check=True, text=True, capture_output=True)


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def macho_dependencies(report):
    # Universal Mach-O output repeats the filename header for each architecture.
    return [line.strip().split(' (compatibility version ', 1)[0]
            for line in report.splitlines()
            if line.startswith('\t') and ' (compatibility version ' in line]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--runtime', type=Path, required=True, help='Graphics runtime seed directory')
    parser.add_argument('--core-binary', type=Path, required=True, help='The single integrated core')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--dmg', action='store_true')
    parser.add_argument('--channel', choices=('local', 'private-review'), default='local')
    args = parser.parse_args()
    output = args.output.resolve()
    if output.suffix != '.app' or output.exists():
        raise SystemExit('Output must be a NEW .app path; existing installations are never overwritten')
    if not args.core_binary.is_file():
        raise SystemExit('Missing integrated core binary')
    for name in RUNTIME_FILES[1:]:
        if not (args.runtime / name).is_file():
            raise SystemExit(f'Missing runtime component: {name}')
    source = ROOT / 'build/launcher/shadPS4QtLauncher.app'
    if not source.is_dir():
        raise SystemExit('Build the edition launcher first')
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='edition-package-', dir=output.parent) as staging:
        app = Path(staging) / output.name
        run('/usr/bin/ditto', source, app)
        qt = ROOT / '.toolchain/Qt/6.10.0/macos'
        run(qt / 'bin/macdeployqt', app, '-always-overwrite', '-codesign=-')
        plist_path = app / 'Contents/Info.plist'
        with plist_path.open('rb') as f:
            info = plistlib.load(f)
        info.update(CFBundleIdentifier='local.ps4mac.edition', CFBundleName='PS4 Mac Edition',
                    CFBundleDisplayName='PS4 Mac Edition', CFBundleShortVersionString='0.1.3',
                    CFBundleVersion='5', LSMinimumSystemVersion='26.0')
        with plist_path.open('wb') as f:
            plistlib.dump(info, f)
        resources = app / 'Contents/Resources'
        manifest = {'product': 'PS4 Mac Edition', 'version': '0.1.3-' + args.channel,
                    'core_source_variant': 'unified', 'gameplay_acceptance_pending': True,
                    'release_ready': False, 'channel': args.channel,
                    'signing': 'ad-hoc; no Developer ID signature or notarization',
                    'launcher_base': 'a2ffd0f38603457d294912a61939e453fbd42de9',
                    'core_base': 'a099dce8c1db4e5915ddfe8fb10f0a404cc0a026',
                    'qt': '6.10.0', 'runtimes': {}}
        slots = ['bundled']
        for slot in slots:
            dest = resources / 'runtime' / slot
            dest.mkdir(parents=True)
            for name in RUNTIME_FILES:
                source_file = args.core_binary if name == 'shadps4' else args.runtime / name
                shutil.copy2(source_file, dest / name)
            icd = dest / 'kosmickrisp_mesa_icd.json'
            data = json.loads(icd.read_text())
            data['ICD']['library_path'] = './libvulkan_kosmickrisp.dylib'
            icd.write_text(json.dumps(data, indent=2) + '\n')
            for name in RUNTIME_FILES[:3]:
                if 'x86_64' not in run('/usr/bin/lipo', '-archs', dest / name).stdout:
                    raise SystemExit(f'{slot}/{name} lacks x86_64 support')
            manifest['runtimes'][slot] = {name: digest(dest / name) for name in RUNTIME_FILES}
        licenses = resources / 'Licenses'
        licenses.mkdir(exist_ok=True)
        shutil.copy2(ROOT / 'LICENSE', licenses / 'PROJECT-GPL.txt')
        for component in ('core', 'qtlauncher'):
            source_license = ROOT / 'vendor' / component / 'LICENSE'
            shutil.copy2(source_license, licenses / f'{component}-LICENSE.txt')
        if (ROOT / 'vendor/core/LICENSES').exists():
            shutil.copytree(ROOT / 'vendor/core/LICENSES', licenses / 'core-SPDX')
        (resources / 'BUILD-MANIFEST.json').write_text(json.dumps(manifest, indent=2) + '\n')
        (resources / 'LOCAL-TEST-NOTICE.txt').write_text(
            'Unofficial local test build based on shadPS4 and QtLauncher.\n'
            'No games, firmware, keys or user saves are included.\n'
            'NOT cleared for public release: component notices, corresponding source,\n'
            'privacy checks and release acceptance still require review.\n'
            'No Developer ID signature or notarization; community preview distribution\n'
            'does not require these, but actual macOS download warnings must be documented.\n')
        # Verify dynamic dependencies do not require the SDK/build/experiment directory.
        for path in app.rglob('*'):
            if not path.is_file() or path.is_symlink():
                continue
            with path.open('rb') as f:
                magic = f.read(4)
            if magic not in (b'\xcf\xfa\xed\xfe', b'\xfe\xed\xfa\xcf', b'\xca\xfe\xba\xbe', b'\xbe\xba\xfe\xca'):
                continue
            for dependency in macho_dependencies(run('/usr/bin/otool', '-L', path).stdout):
                if dependency.startswith('/') and not dependency.startswith(('/usr/lib/', '/System/Library/')):
                    raise SystemExit(f'Nonportable dependency in {path.name}: {dependency}')
            loads = run('/usr/bin/otool', '-l', path).stdout
            rpaths = re.findall(r'cmd LC_RPATH\n\s+cmdsize \d+\n\s+path (.*?) \(offset', loads)
            for rpath in rpaths:
                if not rpath.startswith(('@loader_path', '@executable_path', '/usr/lib', '/System/Library')):
                    raise SystemExit(f'Nonportable RPATH in {path.name}: {rpath}')
        run('/usr/bin/codesign', '--force', '--sign', '-', app)
        run('/usr/bin/codesign', '--verify', '--deep', '--strict', app)
        app.rename(output)
    if args.dmg:
        dmg = output.with_suffix('.dmg')
        if dmg.exists():
            raise SystemExit('App created; refusing to overwrite an existing DMG')
        with tempfile.TemporaryDirectory(prefix='edition-dmg-', dir=output.parent) as source_dir:
            volume = Path(source_dir)
            run('/usr/bin/ditto', output, volume / output.name)
            (volume / 'Applications').symlink_to('/Applications')
            (volume / '本地测试版说明.txt').write_text(
                '将应用拖入 Applications。数据独立保存于用户 Library/Application Support/PS4MacEdition。\n'
                '这是本机开发测试包，不是已公证的公开发行版。不要关闭 Gatekeeper 或删除隔离标记来绕过系统保护。\n'
                '游戏需要自行提供；应用不包含游戏、固件、密钥或存档。\n')
            run('/usr/bin/hdiutil', 'create', '-volname', 'PS4 Mac Edition', '-srcfolder', volume,
                '-format', 'UDZO', dmg)
        print(dmg)
    print(output)


if __name__ == '__main__':
    main()
