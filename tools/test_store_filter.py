#!/usr/bin/env python3
"""Compile the actual production filter, extracted verbatim, in a tiny test TU.
This intentionally tests candidate selection only; it does not claim to exercise
all production AOT/trampoline machinery. No game files are read or executed.
"""
from pathlib import Path
import argparse, subprocess, tempfile

parser = argparse.ArgumentParser()
parser.add_argument('--source', type=Path, required=True, help='core/src/core/cpu_patches.cpp')
parser.add_argument('--externals', type=Path, required=True, help='initialized core externals directory')
args = parser.parse_args()
text = args.source.read_text()

def function(signature):
    start = text.index(signature)
    opening = text.index('{', start)
    depth = 0
    for index in range(opening, len(text)):
        if text[index] == '{': depth += 1
        elif text[index] == '}':
            depth -= 1
            if depth == 0: return text[start:index+1]
    raise ValueError('Unterminated reviewed function')

body = r'''
#include <climits>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <Zydis/Zydis.h>
'''
body += function('static bool MacSplitAvxStoresEnabled()') + '\n'
body += function('static bool FilterMacAvxStore(') + '\n'
body += r'''
int main() {
    setenv("SHADPS4_MAC_SPLIT_AVX_STORES", "1", 1);
    struct Case { const char* name; int64_t displacement; bool expected; };
    const Case cases[] = {
        {"zero", 0, true}, {"positive-small", 8, true},
        {"negative-small", -32, true}, {"min32", INT32_MIN, true},
        {"last-safe", int64_t(INT32_MAX)-16, true},
        {"first-unsafe", int64_t(INT32_MAX)-15, false},
        {"reproduced-overflow", int64_t(INT32_MAX)-7, false},
        {"max32", INT32_MAX, false}
    };
    int failed = 0, total = 0;
    for (const auto& test : cases) {
        ZydisDecodedOperand ops[2]{};
        ops[0].type = ZYDIS_OPERAND_TYPE_MEMORY;
        ops[0].size = 256;
        ops[0].mem.base = ZYDIS_REGISTER_RAX;
        ops[0].mem.segment = ZYDIS_REGISTER_DS;
        ops[0].mem.disp.size = 32;
        ops[0].mem.disp.value = test.displacement;
        ops[1].type = ZYDIS_OPERAND_TYPE_REGISTER;
        ops[1].reg.value = ZYDIS_REGISTER_YMM0;
        const bool actual = FilterMacAvxStore(ops);
        ++total;
        const bool ok = actual == test.expected;
        failed += !ok;
        std::printf("%s %s expected=%d actual=%d\n", ok ? "PASS" : "FAIL", test.name, test.expected, actual);
    }
    std::printf("SUMMARY cases=%d failures=%d\n", total, failed);
    return failed ? 1 : 0;
}
'''
with tempfile.TemporaryDirectory(prefix='avx-filter-test-') as temp:
    directory = Path(temp); unit = directory/'test.cpp'; binary = directory/'test'
    unit.write_text(body)
    includes = [args.externals/'zydis/include', args.externals/'zydis/dependencies/zycore/include']
    command = ['clang++', '-arch', 'x86_64', '-std=c++17', '-DZYDIS_STATIC_BUILD', '-DZYCORE_STATIC_BUILD']
    for include in includes: command += ['-I', str(include)]
    subprocess.run(command+[str(unit),'-o',str(binary)],check=True)
    result = subprocess.run([str(binary)])
    raise SystemExit(result.returncode)
