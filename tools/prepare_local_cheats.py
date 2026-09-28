#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Create a local, fingerprint-checked adapter for the supplied Ragebound cheat. No game writes."""
import argparse
import hashlib
import json
from pathlib import Path
import struct


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--module', type=Path, required=True)
    parser.add_argument('--cheat', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    data = args.module.read_bytes()
    cheat = json.loads(args.cheat.read_text())
    assert cheat['id'] == 'CUSA54473' and cheat['version'] == '01.01'
    count = struct.unpack_from('<H', data, 0x18)[0]
    elf = 0x20 + count * 32
    header = struct.unpack_from('<16sHHIQQQIHHHHHH', data, elf)
    assert header[0][:4] == b'\x7fELF' and header[9] == 56
    ph = [struct.unpack_from('<IIQQQQQQ', data, elf + header[5] + i * header[9])
          for i in range(header[10])]
    segments = []
    for i in range(count):
        flags, offset, size, _ = struct.unpack_from('<QQQQ', data, 0x20 + i * 32)
        if flags & 0x800:
            p = ph[(flags >> 20) & 0xfff]
            if p[0] in (1, 0x61000010):
                mapped = (p[6]+p[7]-1)&~(p[7]-1) if p[7] else p[6]
                segments.append((p[3], p[5], mapped, offset))

    def original(rva, length):
        for va, size, mapped, offset in segments:
            if va <= rva and rva + length <= va + mapped:
                backed = max(0, min(length, size - (rva - va)))
                return data[offset+rva-va:offset+rva-va+backed] + bytes(length-backed)
        raise ValueError('Patch is outside the mapped module')

    origin = 0x802c0000  # Established by nine independent OFF-byte matches, not by version label.
    profile = {'module': 'Il2CppUserAssemblies.prx',
               'module_sha256': hashlib.sha256(data).hexdigest(), 'master': [], 'mods': []}
    for entry in cheat['master']['memory']:
        rva = int(entry['offset'], 16) - origin
        payload = bytes.fromhex(entry['on'])
        profile['master'].append({'rva': f'{rva:x}', 'before': original(rva, len(payload)).hex(),
                                  'on': payload.hex()})
    off_matches = 0
    for mod in cheat['mods']:
        adapted = {'name': mod['name'], 'memory': []}
        for entry in mod['memory']:
            rva = int(entry['offset'], 16) - origin
            off = bytes.fromhex(entry['off']); on = bytes.fromhex(entry['on'])
            assert len(off) == len(on)
            expected = original(rva, len(off))
            for master in profile['master']:
                start = int(master['rva'],16); value=bytes.fromhex(master['on'])
                if start <= rva and rva+len(off) <= start+len(value):
                    expected = value[rva-start:rva-start+len(off)]
                    break
            else:
                off_matches += 1
            if expected != off:
                raise ValueError(f'Original bytes mismatch for {mod["name"]}; no adapter written')
            adapted['memory'].append({'rva': f'{rva:x}', 'off': off.hex(), 'on': on.hex()})
        profile['mods'].append(adapted)
    assert off_matches == 9 and len(profile['mods']) == 8
    ident = 'ragebound-' + profile['module_sha256'][:16]
    ui = {'name': '怒之羁绊 · Mac 金手指适配预览', 'id': 'CUSA54473', 'version': '01.00',
          'source_version': '01.01', 'requires': 'ENABLE_MODULE_CHEATS',
          'credits': cheat.get('credits', []) + ['Mac 适配预览：先核对内存，再提交修改'],
          'mods': [{'name': m['name'], 'type': 'checkbox',
                    'memory': [{'offset': f'macmod:{ident}:{i:x}', 'on': '01', 'off': '00'}]}
                   for i, m in enumerate(profile['mods'])]}
    args.output.mkdir(parents=True, exist_ok=True)
    for filename, value in [(ident+'.profile',profile), ('CUSA54473_01.00_Mac适配.json',ui)]:
        destination=args.output/filename
        if destination.exists(): raise SystemExit('Refusing to overwrite an existing adapter')
        destination.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'profile': ident, 'options': 8, 'original_code_checks': off_matches,
                      'gameplay_tested': False},ensure_ascii=False))


if __name__ == '__main__':
    main()
