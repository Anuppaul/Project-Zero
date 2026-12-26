# R29-A frozen acceptance plan
Parent R28-E verified in project-zero-dev VM (117 package/SDK + 16 lifecycle + 225 recovery checks; clean 0-issue MCP dependency inventory). Preserve R28-A/R28-B/R28-C/R28-D/R28-E and RC1/RC2 candidate archives unchanged.

Gap: R28-C/R28-E transition records use a caller-provisioned symmetric HMAC key, so state authority is shared-secret rather than public-key release authority. Implement a bounded successor native state manager for the exact frozen RC1/RC2 releases using Ed25519 public-key signatures from existing libsodium. The manager embeds one public lab test key only (no private key or production credential in the repository). Compiled code is literal x86-64 bytes with external Python layout/ELF metadata, fixups and tests only. Reuse exact R28-E tree verification, sealed Core admission and atomic transition policy.

Acceptance:
- Deterministic literal-byte ELF and hex; dynamic dependencies exactly libsodium.so.23 (Ed25519), glibc/loader; no W+X, no executable stack, RELRO.
- Versioned 208-byte record: 144-byte semantic body + 64-byte Ed25519 signature. Magic PZDBAC03. Body keeps exact parent/pinned release/current/previous semantics of R28-E v2.
- Exact RC1/RC2 publish, signed activate, upgrade RC1->RC2, rollback RC2->RC1, deactivate, direct RC2 activation/deactivation, status and sealed active Core version/catalog/build/inspect parity. Legacy 120/176-byte HMAC records and old R28-E manager fail closed on v3 state.
- Every request/state byte mutation, invalid signature/key, signed semantic negatives (magic, generation, direction, parent, slot identity/pin, active/previous constraints), mode/pending residue checks, tree mutations and active Core output checks rejected or handled as specified.
- Real SIGKILL/probe checkpoints and lock contention plus injected fsync/rename/unlink denial preserve exact state/pending semantics where implemented.
- Independent Python Ed25519 oracle (deterministic public lab test signer only) and real native executable checks. No C benchmark, no production key custody/revocation, external monotonic anchor, hostile namespace or physical acceptance claim.
