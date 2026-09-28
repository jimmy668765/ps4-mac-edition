# PS4 Mac Edition — unofficial compatibility build

[中文说明](README.zh-CN.md) · [Review checklist](docs/REVIEW_CHECKLIST.md) · [Build notes](docs/BUILD.md)

**Private review draft — not cleared for public release.**

A Mac-focused derivative distribution of [shadPS4](https://github.com/shadps4-emu/shadPS4)
and [QtLauncher](https://github.com/shadps4-emu/shadps4-qtlauncher), not a new emulator
built from scratch. Emulation, graphics and most UI functionality come from upstream.
No affiliation with or endorsement by Sony or the upstream projects is implied.

Our changes cover a narrowly gated Rosetta/AVX-store workaround, managed game-folder
imports, launcher lifecycle fixes, isolated data handling and Mac packaging.

## Private review downloads

Open this repository's **Releases** page while signed in as an authorized reviewer.
The `v0.1.2-review.1` draft pairs a DMG with a full core/launcher source snapshot,
file manifest, runtime manifest and SHA-256 checksums. GitHub's automatic source ZIP
contains the distribution recipes and patches, NOT all upstream source dependencies.

This review DMG uses the existing 0.1.2 launcher and accepted stable core, repackaged
without the experimental candidate core or a personal data-root override. It is
ad-hoc signed, without Developer ID signing or notarization. macOS may warn or block
opening; downloaded/quarantined behavior has NOT been independently accepted.
Do not disable Gatekeeper or remove quarantine to bypass system protection.

**Do not replace your accepted installation with this review package.** Default data
location is `~/Library/Application Support/PS4MacEdition`; existing custom data roots
are not automatically migrated. No games, proprietary firmware/modules, keys, saves,
profiles or private investigation logs are supplied.

## Scope and limitations

- GUI: native arm64; emulator core: x86_64 through Rosetta.
- Software preflight: Apple Silicon, macOS 26 or later, Rosetta present.
- Actual gameplay report: one M4 / macOS 26.5 host and a specific modified
  `CUSA54473` sample. This is NOT a claim about every Ragebound build or other games.
- Managed import accepts unpacked base-game folders, not encrypted PKG, updates or DLC.
- Original folders are retained. Imports stage an independent copy, verify hashes,
  and publish without overwriting an existing title.
- Cheats/patches are inherited experimental features, not validated compatibility claims.

## Evidence, not promises

This repack passed six native CLI lifecycle/relocation checks, including stable-only
core registration. Fifteen Python tooling/policy tests passed. Earlier 0.1.2 testing
covered 29 managed-import scenarios and five IPC scenarios; actual desktop drag/drop
was not validated by the offscreen Qt tests. The user accepted prior 0.1.2 gameplay;
this new repack has not received fresh gameplay/save/relaunch acceptance.

Public release remains blocked on complete dependency provenance/source obligations,
clean-environment checks, actual screenshots, binary build-path sanitization and final
human approval. Do not simply change repository visibility to public: this draft's
binaries still embed builder paths and must be replaced and re-audited first.

## Source and credit

Auditable patches target exact commits in `upstream.lock.json`. Run
`python3 tools/bootstrap_sources.py` to fetch pinned upstream trees/submodules and
apply the **stable** patches into new `vendor/` directories. The candidate patch is
retained for review but its core is NOT in the DMG.

The derivative main code is GPL-2.0-or-later; individual dependencies retain their
own licenses. See [LICENSE](LICENSE) and [third-party review](THIRD_PARTY_NOTICES.md).
An included GPL file is not a certification that every binary distribution obligation
is complete. Implementation was AI-assisted; upstream submissions require separate
human review and compliance with upstream contribution rules.
