# SPDX-License-Identifier: GPL-2.0-or-later
import sys
from pathlib import Path
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from package_app import macho_dependencies
from migrate_local_data import inventory

class PackagingTests(unittest.TestCase):
    def test_universal_headers_are_not_dependencies(self):
        text = ('/private/应用/libplugin.dylib (architecture x86_64):\n'
                '\t@rpath/QtCore (compatibility version 6.0.0, current version 6.10.0)\n'
                '/private/应用/libplugin.dylib (architecture arm64):\n'
                '\t@rpath/QtCore (compatibility version 6.0.0, current version 6.10.0)\n')
        self.assertEqual(macho_dependencies(text), ['@rpath/QtCore', '@rpath/QtCore'])
    def test_thin_binary_header_is_not_dependency(self):
        self.assertEqual(macho_dependencies('/tmp/app:\n\t/usr/lib/libSystem.B.dylib (compatibility version 1, current version 1)\n'), ['/usr/lib/libSystem.B.dylib'])
    def test_real_external_dependency_is_preserved_for_rejection(self):
        self.assertEqual(macho_dependencies('/tmp/app:\n\t/opt/private/sdk/lib.dylib (compatibility version 1, current version 1)\n'), ['/opt/private/sdk/lib.dylib'])
    def test_spaces_and_parentheses_are_not_truncated(self):
        self.assertEqual(macho_dependencies('/tmp/app:\n\t/opt/SDK (test)/lib.dylib (compatibility version 1, current version 1)\n'), ['/opt/SDK (test)/lib.dylib'])

class MigrationTests(unittest.TestCase):
    def test_inventory_relative_and_read_only(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); (root/'存档').mkdir(); file = root/'存档/slot.dat'
            file.write_bytes(b'local synthetic fixture')
            before = file.read_bytes(); result = inventory(root)
            self.assertEqual(list(result), ['存档/slot.dat'])
            self.assertEqual(file.read_bytes(), before)
            self.assertEqual(result, inventory(root))
    def test_symlink_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); (root/'outside').symlink_to('/etc/hosts')
            with self.assertRaises(ValueError): inventory(root)

if __name__ == '__main__': unittest.main()
