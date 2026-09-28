# Source and build review

This is a build recipe under review, NOT a verified clean-machine build claim.

## Restore sources

```
python3 tools/bootstrap_sources.py
```

This refuses existing source directories, fetches the exact upstream commits and
recursive submodules, verifies patch hashes, and applies the stable core and launcher
patches. `--core-variant candidate` is an explicit experimental alternative, not the
runtime delivered in this review. The source archive already contains stable source
and populated source submodules; do not run bootstrap over it.

## Toolchain used for the existing build

- Xcode 27.0 (27A5194q), macOS 26.5, CMake 3.31.10, Ninja 1.13.2.
- Qt 6.10.0 macOS SDK, stored locally at `.toolchain/Qt/6.10.0/macos`.
- ARM64 Qt launcher; x86_64 Release core, macOS deployment target 26.0.
- Runtime graphics: Vulkan loader and KosmicKrisp/Mesa. Exact source/license provenance
  closure for the shipped graphics binaries is still pending. They are NOT downloaded
  automatically by this recipe. Consult the pinned upstream build documents too.

Example launcher configuration with a separately installed, appropriately licensed Qt SDK:

```
cmake -S vendor/qtlauncher -B build/launcher -G Ninja \
  -DCMAKE_PREFIX_PATH="$PWD/.toolchain/Qt/6.10.0/macos" \
  -DCMAKE_OSX_ARCHITECTURES=arm64 -DCMAKE_BUILD_TYPE=Release \
  -DENABLE_UPDATER=OFF -DPS4_MAC_EDITION=ON
cmake --build build/launcher --parallel 4
```

Core configuration used Release, `CMAKE_OSX_ARCHITECTURES=x86_64`,
`CMAKE_OSX_DEPLOYMENT_TARGET=26.0`, `ENABLE_SYSTEM_VULKAN=ON`,
`ENABLE_DISCORD_RPC=OFF`, `ENABLE_UPDATER=OFF`. Check required headers/libraries against
`vendor/core/documents/building-macos.md`; their fresh-machine installation has not yet
been reproduced for this distribution. Do not claim bit-for-bit reproducibility.

`tools/package_app.py --stable-runtime <runtime-directory> --output <new.app>
--channel private-review --dmg` packages a NEW output only. It does not manufacture or
validate the missing provenance of externally supplied graphics libraries.

## Tooling tests and release policy

```
python3 -m unittest discover -s tests -v
```

The release gate's `community-preview` mode records Developer ID/Gatekeeper/notarization
observations without requiring trusted signing. It still requires integrity, privacy,
source/license closure, declared acceptance and explicit public-release approval.
`trusted-distribution` adds the trust checks. Policy unit tests use simulated observations,
not real notarization or gameplay results. No script in this repository publishes releases.
