# R29-C — external monotonic anchor for root-signed keyring freshness

Parent R29-B was lab verified with 403 checks and retained unchanged. R29-C
adds a bounded successor native manager for the exact frozen RC1/RC2 releases:
the manager now requires a separate caller-owned private anchor directory on
FD4 in addition to the managed parent on FD3, and keeps a root-signed monotonic
anchor record there. The anchor binds the managed parent and anchor directory
identities, the keyring generation and the exact SHA-256 of the full keyring
record. A standalone keyring or anchor rollback fails closed; coordinated
rollback of both directories together remains undetectable without an external
root or hardware monotonic counter and is not claimed.

Run `sh verify.sh` from any directory to check frozen hashes, rebuild the
literal native manager, verify ELF/dependency/oracle constraints and replay the
functional and failure/recovery suites in disposable parent/anchor directory
pairs.

R29-C results on the development host:

- 43 artifact/ELF/oracle checks
- 27 anchored keyring lifecycle functional checks
- 475 anchored keyring v5 failure/recovery checks
- 545 checks total; every generated CSV matches the stored cases

The native manager is literal x86-64 machine bytes with external Python ELF
layout/tooling/tests only. Its only direct `NEEDED` entry is
`libsodium.so.23`; glibc and the fixed loader supply the runtime. It embeds
only the public laboratory root key
`4d6a639f72645cfd8621cf9d0e7c980a0c922e10e14fe41bbb93ab05fc100327`.
Root-signed `PZDBKR02` keyrings are 304 bytes (240-byte body + 64-byte root
signature) with four fixed key slots and parent/anchor identities. Root-signed
`PZDBAN01` anchors are 152 bytes (88-byte body + 64-byte root signature) with a
positive sequence, parent/anchor identities, keyring generation and keyring
record SHA-256. State records are 216-byte `PZDBAC05` records (152-byte body +
64-byte release-key signature).

Verified scope: distinct private parent/anchor directories and dual exclusive
locking, composite 456-byte root-signed keyring+anchor bootstrap and update,
generation and sequence monotonicity, additive rotation to keys B and C,
sticky revocation while later-key state remains valid, final all-revoked
fail-closed behavior with root-authenticated anchor authority retained, exact
RC1/RC2 trees and sealed Core admission under Landlock read confinement, all
456 request bytes and all 304 committed keyring / 152 committed anchor / 216
state bytes mutated without committed mutation, signed semantic negatives,
wrong root/release signers, keyring/anchor binding and identity mismatches,
metadata faults, unsafe pending residue, parent-only keyring rollback and
anchor-only rollback detection, missing/orphan anchor and keyring rejection,
pending anchor recovery and finalization by the next mutation, old-magic and
legacy HMAC state rejection, old R28-C/R28-E/R29-A/R29-B managers failing
closed on the new domain and the new manager rejecting an intact R29-B domain,
and 18 real SIGKILL probe checkpoints across keyring, anchor and state commits
with lock contention on both directories plus injected fsync/rename/unlink
denials.

Production key custody and root provisioning, online revocation freshness,
external hardware/remote monotonic roots, coordinated two-directory rollback
protection, rollback of an individually valid state under the current keyring
(inherited R29-B limitation), hostile namespace guarantees, physical power-loss
and hosted/desktop/accessibility acceptance remain open. No final C comparison
or optimization is claimed. See [ABI](ABI.md), [dependencies](DEPENDENCIES.md),
[release gates](RELEASE-GATES.md) and [report](../research/R29-C.md).
