"""Source-archive recipe tests; CMake/pip are stubbed, not a full build claim."""
import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('dependencies', ROOT / 'tools/check_source_dependencies.py')
dependencies = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dependencies)


class SourceArchiveBuildTests(unittest.TestCase):
    def test_gitless_recipe_reaches_cmake_without_git(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'tools').mkdir()
            core = root / 'vendor/core'
            core.mkdir(parents=True)
            (core / 'CMakeLists.txt').write_text('# synthetic source fixture\n')
            for name in ('build_core.sh', 'check_source_dependencies.py'):
                shutil.copy2(ROOT / 'tools' / name, root / 'tools' / name)
            binaries = root / '.venv/bin'
            binaries.mkdir(parents=True)
            # Any git invocation is a failure. No packages are installed and no
            # compilation is performed; only the actual shell control flow runs.
            commands = {'git': 'exit 77', 'python': 'exit 0',
                        'cmake': 'echo called >> "$BUILD_PROBE_LOG"'}
            for name, body in commands.items():
                path = binaries / name
                path.write_text('#!/bin/sh\n' + body + '\n')
                path.chmod(0o755)
            log = root / 'cmake.log'
            result = subprocess.run(['bash', str(root / 'tools/build_core.sh')],
                                    env={**os.environ, 'BUILD_PROBE_LOG': str(log)},
                                    capture_output=True, text=True, timeout=15)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertEqual(log.read_text().splitlines(), ['called', 'called'])
            self.assertEqual((root / 'evidence/core-build.exit').read_text(), '0\n')

    def test_nested_dependencies_and_missing_source(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / '.gitmodules').write_text('[submodule "dep"]\n path = externals/dep\n')
            with self.assertRaisesRegex(ValueError, 'Missing source dependency'):
                dependencies.check_dependencies(root)
            dep = root / 'externals/dep'
            dep.mkdir(parents=True)
            (dep / 'source.c').write_text('/* fixture */\n')
            dependencies.check_dependencies(root)
            (dep / '.gitmodules').write_text('[submodule "child"]\n path = child\n')
            with self.assertRaisesRegex(ValueError, 'Missing source dependency'):
                dependencies.check_dependencies(root)


if __name__ == '__main__':
    unittest.main()
