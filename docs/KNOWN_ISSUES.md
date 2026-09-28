# Known limits

- Actual support evidence is limited to the stated host and exact dual-fingerprint
  game sample. Compatibility detection is intentionally conservative.
- In-level checkpoints are not necessarily persistent saves. A changed save file or
  a successful process exit does not prove completed-level progression survives restart.
- Managed-import GUI regression used Qt offscreen; desktop drag/drop remains unverified.
- The cheats window lists local JSON files matching the game's reported version.
  A mismatched filename is not shown. Renaming cannot make a different binary layout compatible.
- The inherited cheat loader reads `mods`, but does not apply the tested GoldHEN-style
  `master` block. High-address entries can also exceed the core's current signed-32-bit
  `stoi` address parsing. Do not force-enable such files; failure/crash is possible.
  These are source-inspection findings, not an executed cheat test.
- APP_VER and VERSION metadata can differ; displayed version alone is not proof of
  binary compatibility. File addresses and original bytes need separate validation.
- Some UI wording still refers to upstream repositories as “our repository”. It must
  be clarified before public publication; upstream resource links should be preserved.
- Public screenshots, clean-account/machine installation and genuine downloaded-file
  security behavior are pending. No universal compatibility or support commitment is made.
