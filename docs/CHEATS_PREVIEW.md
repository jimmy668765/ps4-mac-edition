# Local module-cheat preview — user gameplay acceptance pending

This branch adds a deliberately scoped, checked module-relative cheat adapter. It is
not a new public release or a claim that arbitrary GoldHEN cheats work.

- Candidate core verifies the loaded module fingerprint and mapped segment boundaries.
- Master prerequisites and option changes form a checked transaction: all original
  byte checks pass before any write. Guest threads pause for the allocation-free commit.
- Prerequisites are installed once, so toggling another option does not reset an active one.
- The launcher checks the new capability, waits for an acknowledgement and reports refusal.
- The original numeric-address path is unchanged; the adapter bypasses its signed-32-bit
  parsing rather than widening arbitrary unchecked memory writes.

Restore this candidate with `python3 tools/bootstrap_sources.py --core-variant candidate`.
The default stable patch remains the previous accepted core. The locally supplied cheat
and game payloads are NOT in this repository. `tools/prepare_local_cheats.py` validates
the exact local source before producing a private `.profile` and UI JSON.

Engineering evidence: core and launcher build; 12 transaction scenarios; 8 enable and
8 disable operations using the real adapter profile in synthetic memory; existing IPC
lifecycle regression; six packaged-app CLI checks. None is a gameplay-effect test.

Local delivery: a separate preview app, independent cloned game/data root, 18 save files
copied and hash-checked, candidate selected by default. Original app/game/saves untouched.
User instructions are next to that private data root. Runtime results are not yet accepted.
Closing the cheat panel does not undo memory changes; restarting the game removes all
hooks. Preview progress is not automatically copied back to the accepted installation.

## R2: reported freeze and loss of audio

The user reported a frozen scene while cheats were enabled, with audio stopping
at the same time. The process had exited before inspection, so there is no live
stack proving the entire incident cause. Do not mark gameplay fixed yet.

A deterministic engineering probe reproduced a real flaw in our previous call
sequence: POSIX pause and resume both send the same nonqueued SIGVTALRM. Under
delayed delivery the signals coalesce: writes occur while a guest still runs,
then that guest sleeps after the supposed resume. The old memory-only tests did
not cover this layer. R2 uses checked, paired Mach thread_suspend/thread_resume
under the guest registry mutex; failures before quiescence reject writes, and
every successful suspend is balanced on all ordinary result paths. Manual
upstream pause remains separate; changing cheats while manually paused is refused.

Regression: extracted legacy negative control fails both quiescence/progress;
production passes 250 rapid cycles, six mocked failure/cleanup cases, and 20
actual executable-code changes observed by a Rosetta worker after resuming.
These are engineering tests, not a replay of the user's game scene.

R2 replaces only the stopped local preview candidate core; accepted app, original
saves and preview saves are hash-checked unchanged. New logs record request,
validation, suspended/resumed counts and transaction outcome for the next report.

## Superseding product decision: one application, integrated cheats

The separate desktop preview was an engineering isolation measure, not an approved
second product. The owner explicitly rejects making users maintain a normal build
and a cheat build, select different cores to obtain features, or manage divergent
progress. The upstream cheat feature and these improvements belong in one application.

Target delivery: one app entry point, one primary data root, one accepted bundled
core by default, one versioned DMG plus its corresponding source. Development builds
and rollback copies belong under internal artifacts, not a second long-lived desktop
product. This decision does not claim that the existing installations have already
been consolidated or that R2 gameplay is accepted. Preserve both sets of saves;
perform a verified in-place upgrade after acceptance, then retire the test entry.
