# Private review → public release

## Prepared
- [x] Private GitHub review repository; no public publication authorized.
- [x] Separate generic 0.1.2 review DMG, stable core only; accepted local installation untouched.
- [x] Pinned upstream commits, stable/candidate patch distinction and source bootstrap recipe.
- [x] Complete core/launcher source snapshot with initialized source dependencies.
- [x] Native CLI lifecycle smoke: 6/6. Python tooling/policy tests: 15/15.
- [x] Chinese/English README, limitations, contribution guidance and issue template.

## Not complete — do not mark these as passed
- [ ] Qt/FFmpeg and Vulkan/KosmicKrisp/Mesa exact provenance, notices and required source delivery.
- [ ] Fresh rebuild with private compiler paths removed (launcher and stable core currently contain them).
- [ ] Rebuild instructions verified on a clean environment.
- [ ] Independent installation, downloaded/quarantined behavior, gameplay and save/relaunch acceptance.
- [ ] Final public candidate screenshots and UI attribution wording cleanup.
- [ ] Public naming/artwork review; no upstream or Sony endorsement.
- [ ] Exact final bytes/content approved by the maintainer for PUBLIC release.

Private review authorization does not authorize changing repository visibility, inviting
collaborators, making a public Release or an upstream PR. Before going public, replace
and audit all binaries and review historical assets; do not just flip the visibility setting.
Developer ID and notarization are optional for the agreed community preview, not a reason
to silently bypass the remaining requirements or to falsify Gatekeeper results.
