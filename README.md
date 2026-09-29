# PS4 Mac Edition — 0.1.3 private review

[中文说明](README.zh-CN.md)

An **unofficial Mac compatibility build** of shadPS4 and its QtLauncher.
Most emulator and UI code is upstream. This project adds scoped Mac compatibility,
managed imports, packaging and checked module-relative cheat support.

## One application, integrated cheats

One application, one primary data root, one bundled core. No separate cheat edition
and no stable/candidate selection needed for the included features. Existing edition
core records are migrated; unrelated user-managed runtimes are retained.

The 0.1.3 core includes the R2 paired Mach thread suspension fix. A deterministic
engineering test reproduces the older lost-signal wakeup flaw. **The user's frozen
scene has not yet been revalidated.** Do not call gameplay fixed or accepted.

## Review delivery

Repository remains private. The 0.1.3 draft is for review, not an approved public
release. Its DMG and corresponding source must be reviewed together. Historical
0.1.2 artifacts are version history, not a second product line.

No games, firmware, keys, saves, private profiles or raw logs are distributed.
Bring your own legally obtained, unpacked game. Compatibility is game/build-specific.
The supplied local Ragebound adapter is not redistributed in this repository.

## Evidence and limitations

Local verification includes eight CLI/config-migration checks, module transaction
fixtures, 250 short suspension cycles, 20 executable-code changes in an x86 worker
and six cleanup/failure cases. CI runs pinned-patch and engineering checks, not the
actual game. Earlier 0.1.2 user acceptance does not certify this new core.

Current test host: Apple Silicon M4, macOS 26.5; launcher arm64, core x86_64/Rosetta.
No claim that all Macs or PS4 titles work. Public gates remain open: embedded build
paths, exact dependency/source compliance, clean-environment acceptance and explicit
publication approval. Ad-hoc signed, without Developer ID/notarization; do not disable
Gatekeeper or remove quarantine to bypass system protection.

## Source and workflow

`python3 tools/bootstrap_sources.py` restores the **single unified** pinned variant.
See [build instructions](docs/BUILD.md), [workflow](docs/WORKFLOW.md),
[known issues](docs/KNOWN_ISSUES.md), [source download](docs/SOURCE_DOWNLOAD.md).

Preserve upstream copyright and GPL-2.0-or-later terms; dependencies have their own
licenses. [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) records unresolved closure.
AI-assisted work is disclosed; upstream contributions require human review and the
upstream contribution rules. This repository is not an official upstream product.
