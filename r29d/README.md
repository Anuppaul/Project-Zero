# R29-D — state-bound external monotonic anchor

Parent R29-C was lab verified with 545 checks and retained unchanged. R29-D
adds a bounded successor native manager for the exact frozen RC1/RC2 releases:
the caller-owned private anchor directory on FD4 now holds a root-signed
monotonic anchor that binds both the keyring and the release-key state. The
192-byte `PZDBAN02` anchor binds parent/anchor identities, keyring generation
and exact keyring SHA-256, plus state generation and exact state SHA-256.
State transitions now require a composite release-signed state plus root-signed
anchor request, and keyring/state transitions both advance the anchor sequence.
Rollback of an individually valid older state under the current keyring is
detected; rollback of only the keyring or only the anchor still fails closed;
coordinated rollback of both directories together remains undetectable without
an external root or hardware monotonic counter and is not claimed.

Run `sh verify.sh` from any directory to check frozen hashes, rebuild the
literal native manager, verify ELF/dependency/oracle constraints and replay the
functional and failure/recovery suites in disposable parent/anchor directory
pairs.

R29-D results on the development host:

- 51 artifact/ELF/oracle checks
- 27 anchored keyring lifecycle functional checks
- 605 anchored keyring v6 failure/recovery checks
- 683 checks total; every generated CSV matches the stored cases

The native manager is literal x86-64 machine bytes with external Python ELF
layout/tooling/tests only. Its only direct `NEEDED` entry is
`libsodium.so.23`; glibc and the fixed loader supply the runtime. It embeds
only the public laboratory root key
`4d6a639f72645cfd8621cf9d0e7c980a0c922e10e14fe41bbb93ab05fc100327`.
Root-signed `PZDBKR03` keyrings are 304 bytes (240-byte body + 64-byte root
signature) with four fixed key slots and parent/anchor identities. Root-signed
`PZDBAN02` anchors are 192 bytes (128-byte body + 64-byte root signature) with
a positive sequence, parent/anchor identities, keyring generation and keyring
record SHA-256, plus state generation and state record SHA-256. State records
are 216-byte `PZDBAC06` records (152-byte body + 64-byte release-key
signature).

Verified scope: distinct private parent/anchor directories and dual exclusive
locking, 496-byte composite root-signed keyring+anchor bootstrap and update,
408-byte composite release-signed state plus root-signed state-bound anchor
transitions, generation and sequence monotonicity, additive rotation to keys B
and C, sticky revocation while later-key state remains valid, final all-revoked
fail-closed behavior with root-authenticated anchor authority retained, exact
RC1/RC2 trees and sealed Core admission under Landlock read confinement, all
496 request bytes and all 304 committed keyring / 192 committed anchor / 216
state bytes mutated without committed mutation, signed semantic negatives,
wrong root/release signers, keyring/anchor/state binding and identity
mismatches, metadata faults, unsafe pending residue, parent-only keyring
rollback, anchor-only rollback and state-only rollback detection, missing/
orphan anchor and keyring rejection, pending anchor recovery and finalization
by the next authenticated mutation, old-magic and legacy HMAC state rejection,
old R28-C/R28-E/R29-A/R29-B/R29-C managers failing closed on the new domain
and the new manager rejecting intact R29-B/R29-C domains, 24 real SIGKILL probe
checkpoints across keyring, anchor, state and state-anchor commits with lock
contention on both directories plus injected fsync/rename/unlink denials.

Production key custody and root provisioning, online revocation freshness,
external hardware/remote monotonic roots, coordinated two-directory rollback
protection, hostile namespace guarantees, physical power-loss and
hosted/desktop/accessibility acceptance remain open. No final C comparison or
optimization is claimed. See [ABI](ABI.md), [dependencies](DEPENDENCIES.md),
[release gates](RELEASE-GATES.md) and [report](../research/R29-D.md).
