# Integrated cheats (historical filename)

0.1.3 replaces the separate preview with a single application and bundled core.
Use `python3 tools/bootstrap_sources.py`; there is no variant selector. Old patches,
commands and split-product instructions remain only in Git/release history.

## Mechanism

The macOS-only module adapter resolves a fingerprinted module plus RVA, validates
loadable ranges and original bytes, installs master prerequisites once and applies
options through a checked transaction. It rejects unsafe profile paths, overlaps,
wrong fingerprints/bytes and partial prevalidation. The UI requires the advertised
capability and a correlated acknowledgement; an acknowledgement is not gameplay proof.
The original game and cheat JSON are not silently modified.

The older fast pause/resume path reused a nonqueued signal. A deterministic negative
control reproduced writes-before-quiescence and lost wakeups. R2 uses checked paired
Mach thread suspension with balanced rollback/resume and refuses manually paused
state. The suspended callback does no allocation, logging, I/O or registry locking.
Resume errors remain explicit failures; the feature is not claimed infallible.

Independent review found that upstream deregistered normally returning guest threads
before exit callbacks, and explicit/cancelled exits could leave stale entries. On Mac,
deregistration now occurs centrally after cleanup/ThreadDtors/TLS callbacks finish.
A regression extracts the production exit and registry functions: four exit paths
and three callback stages, using real pthreads/Mach barriers with synthetic guest and
host bookkeeping. The old control has three missing callback registrations and three
stale exited threads; the corrected path has zero of either. It is not a full-emulator
cancellation or game integration test.

## Evidence and limits

Local fixtures cover 12 memory-transaction scenarios, 8 enables + 8 disables against
the locally generated game profile, six failure/cleanup cases, 250 suspension cycles
and 20 executable-code writes observed after worker resume. No assistant game input
or gameplay soak was performed for this update.

The reported frozen scene/audio loss still requires latest-build user retest. No live
stack was available from the incident; the reproduced defect is not proof of its full
cause. Keep the process alive for stack collection if the freeze recurs.

Disabling an option restores its configured bytes but does not remove master hooks;
closing the panel does not undo edits. Restart resets in-memory changes. Timeout
leaves the control disabled rather than encouraging repeated clicks.

There is no universal support for arbitrary downloaded cheats. The local generator
requires the user's matching module and original JSON; generated profiles and game
payloads are not shipped in Git or the installer. Primary saves and divergent old
preview saves are preserved separately in local rollback; never merge blindly.
