#!/usr/bin/env python3
"""Compile the actual old/new policy functions against a local, never-bundled game fixture."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
EDITION = ROOT / 'vendor/qtlauncher/src/mac_edition'


def function(source, name):
    start = source.index(name + '(')
    start = source.rfind('\n', 0, start) + 1
    brace = source.index('{', start)
    depth = 1; end = brace + 1
    while depth:
        depth += (source[end] == '{') - (source[end] == '}'); end += 1
    return source[start:end]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--game', type=Path, required=True, help='Existing verified eboot.bin; read-only')
    parser.add_argument('--baseline', type=Path, required=True, help='0.1.1 profile.cpp, not a rewritten approximation')
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()
    old = args.baseline.read_text(); new = (EDITION / 'profile.cpp').read_text()
    preamble = '#include "compatibility.h"\n#include <cstdio>\n'
    driver = '''
int main(int argc, char** argv) {
    if (argc != 3) return 99;
    int failures = 0;
    for (int i = 1; i <= 2; ++i) {
        const QString game = QString::fromLocal8Bit(argv[i]);
        bool expected = i == 1;
        QProcessEnvironment env;
        env.insert("SHADPS4_MAC_SPLIT_AVX_STORES", "1");
        MacEdition::ConfigureEnvironment(env, "/synthetic/runtime/shadps4", {"--game",game});
        bool label = MacEdition::IsValidatedSample(game);
        bool enabled = env.value("SHADPS4_MAC_SPLIT_AVX_STORES") == "1";
        if(label != expected || enabled != expected) ++failures;
        printf("case=%s label=%d enabled=%d expected=%d\\n", i==1?"verified":"mismatched-module",label,enabled,expected);
    }
    return failures ? 1 : 0;
}
'''
    with tempfile.TemporaryDirectory(prefix='edition-compat-regression-') as temp:
        temp = Path(temp)
        fixture = temp / 'fixture'; (fixture / 'Media/Modules').mkdir(parents=True)
        subprocess.run(['/bin/cp', '-c', str(args.game), str(fixture / 'eboot.bin')], check=True)
        (fixture / 'Media/Modules/Il2cppUserAssemblies.prx').write_bytes(b'synthetic mismatched module')
        for name, source in [('baseline',old),('current',new)]:
            constants = ''
            if name == 'baseline':
                constants = '\n'.join(line for line in source.splitlines() if line.startswith('const QByteArray ragebound'))
                constants += '\n' + function(source,'Digest')
            code = preamble + '\nnamespace MacEdition {\n' + constants + '\n'
            code += function(source,'IsValidatedSample') + '\n' + function(source,'ConfigureEnvironment') + '\n}\n' + driver
            (temp / f'{name}.cpp').write_text(code)
        (temp / 'CMakeLists.txt').write_text('''cmake_minimum_required(VERSION 3.22)
project(compat_probe LANGUAGES CXX)
set(CMAKE_CXX_STANDARD 23)
find_package(Qt6 REQUIRED COMPONENTS Core)
foreach(name baseline current)
  add_executable(${name} ${name}.cpp)
  target_include_directories(${name} PRIVATE "''' + str(EDITION) + '''")
  target_link_libraries(${name} PRIVATE Qt6::Core)
endforeach()
''')
        cmake = ROOT / '.venv/bin/cmake'
        subprocess.run([str(cmake), '-S',str(temp),'-B',str(temp/'build'),'-G','Ninja',
                        '-DCMAKE_MAKE_PROGRAM='+str(ROOT/'.venv/bin/ninja'),
                        '-DCMAKE_PREFIX_PATH='+str(ROOT/'.toolchain/Qt/6.10.0/macos')], check=True, capture_output=True)
        subprocess.run([str(cmake),'--build',str(temp/'build')], check=True, capture_output=True)
        report = {}
        for name, expected_exit in [('baseline',1),('current',0)]:
            run = subprocess.run([str(temp/'build'/name),str(args.game),str(fixture/'eboot.bin')], capture_output=True,text=True)
            report[name] = {'exit':run.returncode,'output':run.stdout,'expected_exit':expected_exit}
            if run.returncode != expected_exit: raise AssertionError(report)
        args.report.write_text(json.dumps(report,indent=2))
        print(json.dumps(report,indent=2))

if __name__ == '__main__': main()
