# 0.1.3 review checklist

## Engineering

- [x] One bundled runtime; matching upstream-relative unified source patches.
- [x] Fresh patch restore and 19 tooling/thread tests locally passed.
- [x] 12 native module-transaction scenarios locally passed.
- [x] Eight CLI checks including legacy migration and external-runtime preservation.
- [x] Generic app is separate from the personalized local installation.
- [x] Local primary saves and retired preview saves preserved; no game launched by agent.
- [x] Code self-review: migration ownership predicates, scoped single-core packaging,
  source-lock/patch restoration and exporter metadata boundary inspected.
- [x] Independent technical review and re-review: original P1/P2 closed; retained
  bounded concurrency question disclosed in TECHNICAL_REVIEW.md.
- [ ] GitHub automatic checks on final PR head (consult actual check status).
- [ ] User retest of the originally frozen scene on latest app/core.
- [ ] Merge via PR only after required checks and effect acceptance.

## Rollback

Git baseline: `2b5bed3b2e0939a0a0b45ef27cac39c0e426a026`. Revert an approved merge
through a new PR; do not force-reset shared main. Locally retain the previous app,
settings checkpoint and separate save snapshots. Stop the app cooperatively before
swapping versions. Restore app/settings only by default; never overwrite newer user
saves blindly. Verify the primary data-root override and save hashes before launch.

## Public delivery (not authorized)

- [ ] Remove embedded compiler home paths from launcher/core.
- [ ] Close exact Qt/FFmpeg/Vulkan/Mesa license and corresponding-source requirements.
- [ ] Clean-environment install/download and latest-build gameplay acceptance.
- [ ] Final branding/materials/source review and explicit public publication approval.

Ad-hoc integrity checks do not imply Developer ID, notarization or Gatekeeper trust.
No security-setting bypasses. Repository and draft review remain private.
