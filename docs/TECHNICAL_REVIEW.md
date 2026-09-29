# 0.1.3 independent technical review

Initial review of launcher 8e502ca and delivery 8756971 found two blockers:

1. **P1 — guest exit registration:** normal return deregistered before cleanup/
   ThreadDtors/TLS callbacks; explicit/cancelled exit could retain stale entries.
   Core commit e8ed1e1 moves Mac deregistration into the shared ExitThread path after
   the final guest callback, before host state transition/exit. Other platforms keep
   their old path. Production-function extraction tests cover four paths with real
   pthread/registry/Mach barrier and synthetic guest/host bookkeeping. The old control
   has three missing registrations and three stale entries; corrected code has zero.
2. **P2 — archive build entry:** an unconditional submodule update required .git in
   archives which deliberately exclude it. The script now checks core's own metadata,
   validates source dependencies and skips Git for a full archive. A real shell-flow
   test with stubbed pip/CMake and a failing Git sentinel covers the old failure.

Independent read-only re-review closed both original findings within these bounds.
It independently matched 11 core and 18 launcher files plus lock/patch hashes and
checked dependency presence/shell syntax. It did not execute compilation, games or
our tests; 19 Python and 12 transaction test results belong to the implementer's runs.

## Retained P2 concurrency question

A guest can enter PauseGuestThreads from frame dumping while owning the nonrecursive
guest registry mutex. SIGUSR2 asynchronous cancellation at that point can enter exit
and deregistration, attempting the same mutex. No cancellation guard covers this
critical section. This is static reachability, not a reproduced hang or confirmed new
regression: the older exit-inside-lock path was also unsafe/uncertain. The new tests
call the cancellation interrupt function directly, not by real signal delivery, and
do not cover reentrant delivery during frame dumping.

Track this bounded follow-up separately. Investigate deferred cancellation around the
registry critical sections; do not hide it by switching to a recursive mutex. Avoid
claiming the user's earlier freeze was caused by this path. User game-scene acceptance
and final PR checks remain mandatory; technical review is not gameplay acceptance.
