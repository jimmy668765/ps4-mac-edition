#!/usr/bin/env python3
"""Copy a legacy local game/profile into a new private data root; never delete sources."""
# SPDX-License-Identifier: GPL-2.0-or-later
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile


def inventory(root):
    result = {}
    for path in sorted(root.rglob('*')):
        if path.is_symlink():
            raise ValueError(f'Refusing symlink in import: {path}')
        if path.is_dir():
            continue
        if not path.is_file():
            raise ValueError(f'Refusing special file: {path}')
        with path.open('rb') as f:
            result[str(path.relative_to(root))] = hashlib.file_digest(f, 'sha256').hexdigest()
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--game', type=Path, required=True)
    parser.add_argument('--user', type=Path, required=True)
    parser.add_argument('--game-id', required=True)
    parser.add_argument('--destination', type=Path, required=True)
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    game, user, dest = args.game.resolve(), args.user.resolve(), args.destination.absolute()
    if dest.resolve().is_relative_to(game) or dest.resolve().is_relative_to(user):
        raise SystemExit('Destination must be outside both source trees')
    if not re.fullmatch(r'CUSA\d{5}', args.game_id):
        raise SystemExit('Expected a CUSA title ID')
    if dest.exists() or dest.is_symlink():
        raise SystemExit('Destination already exists; merge/overwrite is intentionally unsupported')
    if not (game / 'eboot.bin').is_file() or not (game / 'sce_sys/param.sfo').is_file():
        raise SystemExit('Game is incomplete')
    if not (user / 'config.json').is_file():
        raise SystemExit('Missing legacy user/config.json')
    if subprocess.run(['/usr/bin/pgrep', '-x', 'shadps4'], capture_output=True).returncode == 0:
        raise SystemExit('Exit the emulator normally before copying its saves')
    print(json.dumps({'action': 'COPY ONLY', 'game': str(game), 'user': str(user),
                      'destination': str(dest), 'apply': args.apply}, ensure_ascii=False))
    if not args.apply:
        return
    before_game, before_user = inventory(game), inventory(user)
    dest.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix='.ps4mac-import-', dir=dest.parent))
    try:
        (stage / 'Games').mkdir()
        (stage / 'launcher').mkdir()
        (stage / 'Addons').mkdir()
        game_target = stage / 'Games' / args.game_id
        # APFS clone: own directory entries, copy-on-write data, no symlinks to the source.
        subprocess.run(['/bin/cp', '-cR', str(game), str(game_target)], check=True)
        subprocess.run(['/bin/cp', '-cR', str(user), str(stage / 'user')], check=True)
        if inventory(game_target) != before_game or inventory(stage / 'user') != before_user:
            raise RuntimeError('Copied data differs from source; no installation performed')
        config_path = stage / 'user/config.json'
        config = json.loads(config_path.read_text())
        config.setdefault('General', {})['install_dirs'] = [{'enabled': True, 'path': str(dest / 'Games')}]
        config['General']['addon_install_dir'] = str(dest / 'Addons')
        config_path.write_text(json.dumps(config, indent=2, ensure_ascii=False) + '\n')
        if inventory(game) != before_game or inventory(user) != before_user:
            raise RuntimeError('Source changed during migration; retry only after all games are closed')
        receipt = {'operation': 'copy-only', 'source_game': str(game), 'source_user': str(user),
                   'game_id': args.game_id, 'game_files': before_game, 'user_files_before': before_user,
                   'changed_copy_only': ['user/config.json: game/addon library paths'],
                   'originals_unchanged': True, 'old_files_safe_to_delete': False,
                   'reason': 'New app gameplay, saves and rollback still require acceptance'}
        (stage / 'migration-receipt.json').write_text(json.dumps(receipt, indent=2, ensure_ascii=False))
        if dest.exists():
            raise RuntimeError('Destination appeared during migration; refusing to overwrite')
        stage.rename(dest)
        os.chmod(dest, 0o700)
        print(f'Copied and verified. Originals retained. New data root: {dest}')
    except Exception:
        print(f'Incomplete staging retained for inspection: {stage}')
        raise


if __name__ == '__main__':
    main()
