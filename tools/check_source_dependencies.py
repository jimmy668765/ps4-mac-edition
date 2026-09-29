#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Validate populated source dependencies without requiring Git metadata."""
import argparse
import configparser
from pathlib import Path


def check_dependencies(repository):
    repository = Path(repository).resolve()
    if not repository.is_dir():
        raise ValueError(f'Missing source directory: {repository}')
    modules = repository / '.gitmodules'
    if not modules.exists():
        return
    config = configparser.ConfigParser(interpolation=None)
    config.read_string(modules.read_text())
    for section in config.sections():
        relative = Path(config[section]['path'])
        dependency = (repository / relative).resolve()
        if relative.is_absolute() or dependency == repository or not dependency.is_relative_to(repository):
            raise ValueError(f'Invalid source dependency path: {relative}')
        if not dependency.is_dir() or not any(p.name != '.git' for p in dependency.iterdir()):
            raise ValueError(f'Missing source dependency: {relative}; use the complete source archive or initialize Git submodules')
        check_dependencies(dependency)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('repository', type=Path)
    args = parser.parse_args()
    try:
        check_dependencies(args.repository)
    except (OSError, ValueError, configparser.Error, KeyError) as exc:
        raise SystemExit(str(exc)) from exc
    print('Source dependency directories are populated (Git metadata not required).')


if __name__ == '__main__':
    main()
