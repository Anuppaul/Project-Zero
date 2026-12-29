# R29-E — Atomic native transition snapshot

New native selector `snapshot` on `dbes-transition-snapshot` returns one
736-byte diagnostic record for the root-signed keyring, release-key-signed
state and effective root-signed anchor under the same two cooperative
directory locks. It uses the unchanged R29-D admission, authentication,
active-target verification and write path. Unlike collecting three separate
status calls, it does not release the directory locks between observations.

The original R29-D executable is frozen. A deterministic direct-byte
extension inserts 431 bytes of instructions/data into unused RX page space,
redirects two exact pinned branch sites and extends only the RX segment size.
The native image remains **69,808 bytes**, retains all 12 original commands,
its existing dynamic libsodium dependency, non-executable stack and no W+X
segment. Python is external byte layout and verification tooling, not runtime
orchestration. No compiler or assembler is used.

## ABI

Same private parent FD3 and external anchor FD4, owner/mode/identity
checks, nonblocking locks, effective pending-anchor semantics and public
laboratory signing keys as R29-D. Use only an authorized disposable lab
fixture. Successful exit 0 returns exactly 736 bytes on stdout:

| Offset | Size | Value |
|---:|---:|---|
| 0 | 8 | ASCII PZDBSN01 |
| 8 | 4 | little-endian version 1 |
| 12 | 4 | little-endian record size 736 |
| 16 | 4 | flags: bit 0 keyring present, bit 1 state present, bit 2 effective anchor is pending |
| 20 | 4 | reserved zero |
| 24 | 304 | exact keyring, or zero bytes if absent |
| 328 | 216 | exact state, or zero bytes if absent |
| 544 | 192 | exact effective anchor, or zero bytes if keyring absent |

The selector validates an existing state's signature against the authenticated
keyring even when a valid anchor binds its exact bytes, and checks the active
published tree when the state is active. It does not verify the inactive
retained target. An absent committed keyring/state is reported as such, not
as proof that there is no pending residue. When matching pending is effective
it reports that anchor without finalizing it. It does not modify files.
Errors use inherited exit 1; no validation-failure report is emitted.
I/O errors can leave a partial report, which must be discarded.
The wrapper report and pending flag are not independently signed; the three
embedded records carry the existing signatures and bindings. Local cooperative
locking is not hostile same-UID protection or remote attestation.

## Cloud verification

```sh
./r29e/verify.sh
```

Requires Linux x86-64, existing libsodium.so.23, Python cryptography for the
external public-lab oracle, and frozen RC1/RC2 archives and deployers checked
by SHA-256. Actual native installation, signed transitions, exact snapshot
bytes, legacy status/build/inspect/catalog/version, rollback, lock refusal,
signature/hash/target tampering, key rotation/revocation, and constructed
pending-anchor recovery fixtures are tested. The 34 named check groups are
not a replay of the 683 inherited R29-D groups. No exclusive owner signing
authority or production certification is established; no owner desktop work
is required for this scoped development qualification.

[Evidence](observation.json) · [Frozen input hashes](SOURCE-SHA256SUMS)
