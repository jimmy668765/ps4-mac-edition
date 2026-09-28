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
