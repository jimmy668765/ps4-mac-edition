# Project operating instructions

Read README.md, docs/BUILD.md, docs/WORKFLOW.md and the actual Git status before edits.
Use one isolated task branch named owner/{feat,fix,docs,refactor}/topic. Changes to
main/staging require PR, checks, technical review, effect acceptance and rollback.
Commit/push before handoff; state branch, commit, push status, tests and blockers.
Do not infer game compatibility from synthetic tests. No game, firmware, keys, saves,
private adapters or unsanitized logs in Git or release assets. No public release or
visibility change without explicit approval. Keep the user-facing product unified.
