#!/usr/bin/env python3
"""Restore only pinned superproject sources for patch/engineering CI. No runtime or game."""
import hashlib,json,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def main():
    lock=json.loads((ROOT/'upstream.lock.json').read_text())
    for component in ('core','qtlauncher'):
        record=lock[component];patch=ROOT/record['patch'];target=ROOT/'vendor'/component
        if hashlib.sha256(patch.read_bytes()).hexdigest() != record['patch_sha256']:
            raise SystemExit(f'Patch hash mismatch: {component}')
        if target.exists(): raise SystemExit(f'Refusing existing source directory: {target}')
        target.mkdir(parents=True)
        def run(*args): subprocess.run(['git','-C',str(target),*args],check=True)
        run('init');run('remote','add','origin',record['url'])
        run('fetch','--depth','1','origin',record['revision'])
        run('checkout','--detach','FETCH_HEAD')
        run('apply','--check',str(patch));run('apply',str(patch))
    subprocess.run(['git','-C',str(ROOT/'vendor/core'),'submodule','update','--init','--depth','1','externals/json'],check=True)
    print('Pinned patches restored; this is not a full build or gameplay test.')

if __name__=='__main__':main()
