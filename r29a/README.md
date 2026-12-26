# R29-A — Ed25519 public-key release/transition authority

Parent R28-E was freshly verified in the `project-zero-dev` VM: 117 package/SDK
checks (all 9 MCP checks), 16 lifecycle checks and 225 failure/recovery checks
passed, with a clean 0-issue optional dependency inventory. R29-A preserves the
frozen RC1/RC2 archives and replaces the caller-provided symmetric HMAC key with
a native state manager that pins one public laboratory test key.

Run `sh verify.sh` from any directory to check all frozen hashes, rebuild the
literal native manager, verify ELF/dependency/oracle constraints and replay the
functional and failure/recovery suites in disposable directories.

R29-A results in the `project-zero-dev` VM:

- 23 artifact/ELF/oracle checks
- 16 signed RC2 lifecycle functional checks
- 201 signed RC2 failure/recovery acceptance checks
- 240 checks total; every generated CSV matches the stored cases

The native manager is literal x86-64 machine bytes with external Python ELF
layout and tests only. Direct `NEEDED` is exactly `libsodium.so.23`; glibc and
the fixed loader supply the dynamic runtime. `sodium_init` and
`crypto_sign_verify_detached` authenticate a versioned `PZDBAC03` 208-byte record
(144-byte semantic body plus 64-byte Ed25519 signature). The only private key
used by tests is derived reproducibly from a public laboratory seed in external
Python tooling; no private key or production credential is stored in the
repository or native artifact.

The manager accepts parent FD3 only, closes higher descriptors, validates the
private parent and pinned RC1/RC2 release paths, verifies exact trees, and runs
exact Core executables from a sealed memfd through `execveat`. Legacy 120/176
byte HMAC states and old R28-C/R28-E managers fail closed on v3 state; signed
old-magic records, wrong authority, mutated record bytes, malformed signed
semantics, unsafe pending residue, tree faults and injected checkpoint/syscall
failures are rejected or recovered as specified.

Production key custody, rotation and revocation, external monotonic state,
hostile namespace guarantees, physical power-loss and hosted/desktop/
accessibility acceptance remain open. No final C comparison or optimization is
claimed. See [ABI](ABI.md), [dependencies](DEPENDENCIES.md),
[release gates](RELEASE-GATES.md) and [report](../research/R29-A.md).
