# R29-B — root-signed keyring, rotation and revocation

Parent R29-A was lab verified with 240 checks and retained unchanged. R29-B
adds a bounded successor native manager for the exact frozen RC1/RC2 releases:
one embedded public laboratory root Ed25519 trust anchor authenticates a
versioned root-signed keyring, release keys can be rotated additively, revoked
keys become sticky, and v4 state records are bound to an active release key.

Run `sh verify.sh` from any directory to check frozen hashes, rebuild the
literal native manager, verify ELF/dependency/oracle constraints and replay the
functional and failure/recovery suites in disposable directories.

R29-B results on the development host:

- 33 artifact/ELF/oracle checks
- 27 root-signed keyring lifecycle functional checks
- 343 root-signed keyring v4 failure/recovery checks
- 403 checks total; every generated CSV matches the stored cases

The native manager is literal x86-64 machine bytes with external Python ELF
layout/tooling/tests only. Its only direct `NEEDED` entry is
`libsodium.so.23`; glibc and the fixed loader supply the runtime. It embeds
only the public laboratory root key
`4d6a639f72645cfd8621cf9d0e7c980a0c922e10e14fe41bbb93ab05fc100327`.
Root-signed `PZDBKR01` keyrings are 288 bytes (224-byte body + 64-byte root
signature) with four fixed key slots. State records are 216-byte `PZDBAC04`
records (152-byte body + 64-byte release-key signature).

Verified scope: trusted root-signed bootstrap into a fresh private parent,
generation-monotonic keyring update, additive rotation to keys B and C,
revocation of keys A and B while later-key state remains valid, state/requests
signed by revoked keys failing closed, final all-revoked fail-closed behavior,
exact RC1/RC2 tree and sealed Core admission under Landlock read confinement,
all keyring/state request and committed record byte mutations, signed semantic
negatives, wrong root/release signers, keyring metadata faults, unsafe pending
residue, old-magic and legacy HMAC state rejection, old managers failing closed
on v4 state, and 30 real SIGKILL probe checkpoints with sibling lock contention
plus injected fsync/rename/unlink/fsync denials.

Production key custody and root provisioning, online revocation freshness,
external monotonic state, hostile namespace guarantees, physical power-loss and
hosted/desktop/accessibility acceptance remain open. No final C comparison or
optimization is claimed. See [ABI](ABI.md), [dependencies](DEPENDENCIES.md),
[release gates](RELEASE-GATES.md) and [report](../research/R29-B.md).
