# Unified source and build

This is a build recipe, not a clean-machine or bit-for-bit reproducibility claim.

`python3 tools/bootstrap_sources.py` refuses existing vendor directories, fetches
pinned upstream revisions and recursive submodules, checks patch SHA-256 and applies
one unified core/launcher variant. Do not bootstrap over the full source archive.
`build_core.sh` initializes submodules only in a real core Git checkout. In the full
Git-less archive it verifies populated dependencies and proceeds to CMake without
running Git. A control-flow test stubs pip/CMake; it is not a clean-machine build.

Tested local toolchain: Xcode 27.0, macOS 26.5, CMake 3.31.10, Ninja 1.13.2,
Qt 6.10.0 SDK at `.toolchain/Qt/6.10.0/macos`. Create `.venv` and install the build tools
there. Consult pinned upstream build documents for dependencies.

```sh
bash tools/build_core.sh
cmake -S vendor/qtlauncher -B build/launcher -G Ninja \
  -DCMAKE_PREFIX_PATH="$PWD/.toolchain/Qt/6.10.0/macos" \
  -DCMAKE_OSX_ARCHITECTURES=arm64 -DCMAKE_BUILD_TYPE=Release \
  -DENABLE_UPDATER=OFF -DPS4_MAC_EDITION=ON
cmake --build build/launcher --parallel 4
python3 tools/package_app.py --runtime <graphics-runtime-directory> \
  --core-binary build/core/shadps4 --output <NEW.app> --channel private-review --dmg
```

Graphics directory must supply `libvulkan.dylib`, `libvulkan_kosmickrisp.dylib` and
`kosmickrisp_mesa_icd.json`. Their provenance and required source/license closure are
still pending; this command neither downloads them nor certifies compliance.
Only one `runtime/bundled` core is packaged. No data-root override belongs in the
redistributable app. Local private data overrides are not release artifacts.

```sh
python3 -m unittest discover -s tests -v
python3 tools/smoke_app.py --app <app> --report <local-report.json>
```

CI restores patch targets without all build dependencies, then tests tooling and
native thread/transaction mechanisms. It is not a full GUI/core build or gameplay QA.
The full archive includes pinned source dependencies but not the Qt SDK or all
required corresponding source for separately supplied graphics binaries.
