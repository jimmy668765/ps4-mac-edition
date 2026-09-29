#!/usr/bin/env python3
"""Export pinned local source trees without Git metadata, builds, games or user data."""
# SPDX-License-Identifier: GPL-2.0-or-later
import argparse
import hashlib
import io
import json
from pathlib import Path
import subprocess
import tarfile

ROOT = Path(__file__).resolve().parents[1]
FORBIDDEN = {'.prx', '.pkg', '.sav', '.p12', '.mobileprovision'}


def source_files(repository):
    raw = subprocess.check_output(['git', '-C', str(repository), 'ls-files', '-z', '--cached', '--others', '--exclude-standard'])
    for name in sorted(set(raw.decode().split('\0')) - {''}):
        path = repository / name
        if path.is_dir() and not path.is_symlink():
            # Gitlinks identify the pinned source dependencies, not arbitrary directories.
            if (path / '.git').exists():
                yield from source_files(path)
        elif path.is_file() or path.is_symlink():
            yield path


def main():
    parser = argparse.ArgumentParser(); parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--metadata-root', type=Path, help='Clean allowlisted Git delivery tree for recipes/docs')
    args = parser.parse_args()
    if args.output.exists(): raise SystemExit('Refusing to overwrite a source archive')
    files = []
    for component in ('core', 'qtlauncher'):
        files.extend(source_files(ROOT / 'vendor' / component))
    files = [(p.relative_to(ROOT),p) for p in files]
    if args.metadata_root:
        metadata = args.metadata_root.resolve()
        tracked = subprocess.check_output(['git','-C',str(metadata),'ls-files','-z']).decode().split('\0')
        files += [(Path(name),metadata/name) for name in tracked if name and not name.startswith('vendor/')]
    else:
        for folder in ('tools', 'tests', 'patches', 'docs'):
            files.extend((p.relative_to(ROOT),p) for p in (ROOT / folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts)
        files += [(Path(name),ROOT/name) for name in ('LICENSE','README.md','upstream.lock.json')]
    files = sorted(set(files))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    manifest = {}
    with tarfile.open(args.output, 'w:gz', compresslevel=1) as archive:
        for relative, path in files:
            if '.git' in relative.parts or path.suffix.lower() in FORBIDDEN or path.name in ('eboot.bin', 'keys.json'):
                raise RuntimeError(f'Unexpected non-source/private candidate: {relative}')
            if path.is_symlink():
                if not path.resolve().is_relative_to(ROOT / 'vendor'):
                    raise RuntimeError(f'Symlink escapes source tree: {relative}')
                entry = archive.gettarinfo(path, arcname='ps4-mac-edition/' + str(relative))
                entry.uid = entry.gid = 0
                entry.uname = entry.gname = ''
                entry.mtime = 0
                archive.addfile(entry)
                manifest[str(relative)] = {'symlink': entry.linkname}
                continue
            data = path.read_bytes()
            # Do not embed the builder's home directory in public-facing prose/scripts.
            if path.suffix in ('.md', '.json', '.py', '.sh', '.txt', '.patch'):
                data = data.replace(str(Path.home()).encode(), b'$HOME')
            entry = tarfile.TarInfo('ps4-mac-edition/' + str(relative))
            entry.size = len(data); entry.mode = path.stat().st_mode & 0o777
            entry.mtime = 0
            archive.addfile(entry, io.BytesIO(data))
            manifest[str(relative)] = hashlib.sha256(data).hexdigest()
        note = (
            'Local source review package, NOT a complete public-release compliance certification.\n'
            'Check upstream.lock.json for the selected core source variant.\n'
            'This unified source variant includes module cheats and the paired Mac thread barrier.\n'
            'vendor/qtlauncher contains the edition changes. Pinned source submodules are included.\n'
            'Qt 6.10.0 SDK and bundled Vulkan/Mesa binary provenance/notices require separate\n'
            'corresponding-source/license closure before public binary distribution.\n'
            'No games, firmware, private keys, saves, runtime profiles or experiment logs included.\n'
            'AI-assisted implementation; upstream contributions require human review and disclosure.\n'
        ).encode()
        entry = tarfile.TarInfo('ps4-mac-edition/SOURCE-DELIVERY-NOTES.txt'); entry.size = len(note); entry.mode = 0o644
        archive.addfile(entry, io.BytesIO(note))
    report = {'source_files': len(manifest), 'archive_sha256': hashlib.sha256(args.output.read_bytes()).hexdigest(),
              'complete_public_release_compliance': False, 'files': manifest}
    args.output.with_suffix('.manifest.json').write_text(json.dumps(report, indent=2))
    print(f'Exported {len(manifest)} source files to {args.output}')


if __name__ == '__main__': main()
