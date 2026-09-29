# Known issues — 0.1.3

- Static review found a possible registry-lock reentry when frame-dump guest pause
  collides with SIGUSR2 asynchronous cancellation. Not reproduced and not established
  as a new regression; see TECHNICAL_REVIEW.md. Signal reentry is not covered by the
  direct-call lifecycle fixture.
- User-observed freezing/audio loss from the earlier cheat build is not yet cleared
  by a same-scene gameplay retest. The lost-signal mechanism was independently
  reproduced and fixed; there may be additional game/cheat-specific issues.
- Arbitrary cheat files/versions are not supported by inference. The local adapter
  requires a matching module fingerprint and original bytes. Master hooks remain
  until game exit; closing the panel does not undo them. Restart resets in-memory edits.
- Public readiness is false: binary path sanitization, dependency/source obligations,
  clean-machine verification and final human publication approval remain outstanding.
- No Developer ID/notarization; describe actual macOS warnings rather than bypassing them.
- Save-file writes and prior gameplay do not establish a complete permanent-progression
  acceptance test. Other machines, later levels, audio and controllers need bounded tests.
