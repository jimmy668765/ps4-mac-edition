# Collaboration and release contract

All Git-managed code projects follow the owner's cross-project v1.1 workflow.
- Read the project MD, verify actual Git state, fetch the current base before work.
- One task/session per branch and isolated worktree; owner/{feat,fix,docs,refactor}/topic.
- Keep main usable. Commit and push work; do not push implementation directly to main.
- A PR is mandatory for main/staging. Require passing automated checks, technical
  code review, latest-build effect acceptance and a concrete rollback point.
- Merge authorization is not evidence that a failing game/feature has been accepted.
- Push, merge, install/deploy and public release are separate actions and authorizations.
- Report branch, commit, push status, tests and remaining work; never fabricate progress.
- Only remove completed, merged branches; preserve unpublished/unmerged work.

For this desktop product, engineering isolation stays internal. One public-facing app,
one default core, one primary data root. Preserve user saves and reversible upgrades.
The repository remains private until separate explicit approval of final release bytes.

0.1.3 effect gate: the previously frozen game scene must be retested by the user.
CLI/unit/CI success does not satisfy that gate. The old main commit is the Git rollback
point; the previous local app and both save sets remain in local internal backup.
