# R29-M — Native offline release authentication

A separate trusted-entry verifier for the exact R29-L unified release
(540,240 bytes). The verifier does not execute the supplied release.
It checks a detached Ed25519 signature under a distinct pinned laboratory
distribution root, the exact frozen profile, whole-image SHA-256 and all
eight ordered component SHA-256 values.

| Artifact | Bytes | SHA-256 |
|---|---:|---|
| Static entry `dbes-release-auth` | 9,120 | f7047a5423c71ded65ab1f8bdc088c1d336188ac361bb0ce2e727d33eedbfb72 |
| Embedded dynamic checker | 8,368 | 387c466f0cf4d2620e1b20bfd6a0fb583de50903f912f87fd6aaacb6223d5093 |
| Signed manifest fixture | 608 | 8cb81518bb8f6029b366e4813e8c2a93ae6957b7119544551d72fe8d91583658 |

The static entry copies the exact embedded checker to a sealed executable
memfd with checked complete seals and execveat using an empty environment.
The checker uses system libsodium.so.23 through the existing R29-D
dynamic ELF layout for Ed25519 and a pinned native SDK SHA-256 body
for hashes. All new instructions are literal machine-code bytes;
Python performs external packing, fixture signing and testing only.

## Native ABI

`dbes-release-auth verify` requires FD3 = opened candidate regular file,
FD4 = opened signed manifest regular file, in addition to valid stdio.
No paths, network or caller-supplied public key are accepted. Authority
FDs may not be O_PATH. Candidate and manifest can be sealed memfds.
The checker uses bounded pread from offset zero, refuses extra/truncated
bytes, and compares before/after file metadata (device, inode, links,
mode/owner/group, length and modification/change times). File offsets
are preserved. Hashes and signature apply to the captured bytes; this
is neither a permanent pathname guarantee nor a hostile-writer sandbox.
No candidate code is executed or installed; no file writes.

Success returns 0 and emits exactly the verified 608-byte manifest;
refusal returns 1, or 4 for static entry I/O/launch failures. Ordinary
negative tests emit no success bytes. The returned manifest is public and
deterministic, not independent evidence that a particular verification ran.
An output I/O failure can return a partial report, so require exit 0 and
complete output. Invoke the static entry, not the dynamic checker directly.

## Serialized manifest (LE)

| Offset | Size | Field |
|---:|---:|---|
| 0 | 8 | `PZREL001` |
| 8 | 4 | schema 1 |
| 12 | 4 | header size 96 |
| 16 | 8 | release size 540240 |
| 24 | 8 | lab distribution generation 1 |
| 32 | 4 | segment count 8 |
| 36 | 4 | flags 1 = lab |
| 40 | 4 | target 1 = Linux x86-64 |
| 44 | 4 | reserved zero |
| 48 | 32 | SHA-256 of entire R29-L release |
| 80 | 16 | truncated SHA-256 of pinned public key |
| 96 | 448 | eight ordered 56-byte records |
| 544 | 64 | Ed25519 signature over bytes 0–543 |

Each component record is `<IIQQ32s`: ID, kind (1 executable including
dispatcher, 2 archive), offset, byte length, SHA-256. IDs 1–8 represent
dispatcher, bootstrap, deployer RC1, deployer RC2, archive RC1, archive RC2,
recovery RC1, recovery RC2. The partition is contiguous and covers the
full exact release. The compiled profile includes all metadata and hashes.
A correctly re-signed manifest for any different release is refused.

## Trust architecture and scope

- Distribution root is separate from R29-D's laboratory state/anchor
  keys. Its public key is pinned inside the checker, and the checker
  hash is pinned in the static entry.
- The intentionally reproducible **public test seed** in
  `make_fixture.py` has no production authority. A party who knows it
  can sign lab manifests. This milestone establishes mechanics and exact
  release recognition, not adversarial authenticity from a secret key.
- An authentic verifier must be established out of band. Its pinned
  digest is provided for independent verification; a repository digest
  is not itself a production trust anchor. System loader/libsodium and
  kernel are trusted. No production key material was created or requested.
- Future production needs an independently trusted public root, private
  signing ceremony/storage, version and authorization policy, and
  authenticated execution of a captured image without a later pathname
  race. This milestone is offline authentication only; it never launches
  the candidate. No key rotation, revocation or freshness guarantee here.

## Verification

```sh
./r29m/verify.sh
```

360 inherited recovery/release tests replayed on their existing artifacts
and 76 new native authentication groups. Includes independent Ed25519
and segment digest oracle, exact read-only reports, sealed inputs,
wrong descriptor types, loader environment isolation, I/O failures,
first/last byte mutation in each segment, wrong key, invalid signature,
correctly re-signed bad fields/reordered records and an altered artifact
with a matching lab signature. Real Linux x86-64 ext4/tmpfs/memfd.
No physical desktop, production qualification or power-loss claim.
