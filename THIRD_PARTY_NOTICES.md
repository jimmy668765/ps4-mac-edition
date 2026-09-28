# Third-party inventory — review draft, incomplete

This is an inventory of known components, NOT a compliance certification.

| Component | Revision/version evidence | Current status |
|---|---|---|
| shadPS4 | pinned commit in upstream.lock.json, stable patch | main code GPL-2.0-or-later; root license and source-file notices preserved |
| QtLauncher | pinned commit in upstream.lock.json, edition patch | main code GPL-2.0-or-later; root license and source-file notices preserved |
| Source submodules | pinned upstream Git links; full source snapshot | included source notices retained; per-component SPDX inventory still pending |
| Qt frameworks/plugins | SDK 6.10.0 | exact module license selection, accompanying notices and source obligations pending |
| Multimedia/FFmpeg libraries | deployed with Qt SDK | exact versions/build flags/license obligations pending |
| Vulkan loader | SHA-256 in BUILD-MANIFEST.json | exact source release/build provenance and notices pending |
| KosmicKrisp/Mesa | SHA-256 in BUILD-MANIFEST.json | exact source release/build provenance and notices pending |

Upstream and third-party copyrights remain with their respective holders. A root GPL
license does not relicense separately licensed dependencies, artwork or trademarks.
Source archive coverage is core, launcher, their source dependencies and distribution
recipes; it is not asserted to close Qt SDK or graphics binary corresponding-source duties.
No proprietary game/firmware payload, key material, saves or private runtime profiles
are part of this review package. Do not reuse these draft binaries for public distribution.
