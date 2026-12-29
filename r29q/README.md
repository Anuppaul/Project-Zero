# R29-Q — Segmented distribution trust lifecycle

A distinct native gate extends R29-P's independently signed trust history
from eight to 32 epochs, with three explicit rollover boundaries. No
history is discarded or compacted. The full policy and anchor chains remain
directory-bound, root-signed, independently anchored and checked on every
admission. The gate fails closed at capacity.

| Artifact | Bytes | SHA-256 |
|---|---:|---|
| Static `dbes-rollover-trust` | 35,268 | e8fba9a679186eef515f91450118411416ff4d36a87a60a87a2c65a781404e1c |
| Embedded dynamic `dbes-rollover-checker` | 32,944 | ac19441c3d8e867d289e68fc23d62b4ff9f479efd701f771aa20d24d5c914521 |

Native code remains literal x86-64 bytes assembled into ELF by external
packing and relocation tools (no compiler or assembler); pinned native
SHA-256 and trusted libsodium.so.23 Ed25519 verification are unchanged.
The deterministic signing fixtures remain public lab data only.

## Segments

| Segment | Epochs | Required rollover marker |
|---|---|---|
| 1 | 1–8 | None |
| 2 | 9–16 | Epoch 9 |
| 3 | 17–24 | Epoch 17 |
| 4 | 25–32 | Epoch 25 |

The [R29-P ABI](../r29p/README.md) is unchanged for this distinct executable.
Both journal name sequences extend to 32. The native gate rejects a
namespace entry at either epoch 33 sentinel and refuses to append epoch
33. It does not claim to enumerate arbitrary unrelated filenames.

Policy record size and encoding remain unchanged except signed u64 at
offset 72: zero for ordinary records, one at epochs 9, 17 and 25, with
all other values refused. Existing first-segment policies have zero at
this offset and need no rewriting. A rollover requires the exact previous
policy digest, next epoch, valid root signature, and new generation floor
strictly greater than the previous generation ceiling. At least one new
active delegate is required. Every previous delegate is retired at that
boundary; all populated new slots must be active, with reserved zero and
valid key ID. Ordinary transitions preserve existing slot identities and
revoked tombstones, and may add active keys to empty slots.

The native checker retains every prior 16-byte key ID from all 32 policies
in bounded private memory when scanning; a newly admitted delegate cannot
match any historic key ID, even if the old key was active rather than
explicitly revoked at rollover. Within a segment, existing active keys may
remain and active-to-revoked transitions are allowed as before. Signer
uniqueness is checked in each policy. No root key rotation occurs.

Each rollover is committed via the existing two-authority protocol:
1. Root-sign the marked policy with disjoint generation range and fresh keys.
2. Trust-update publishes the exact next policy.
3. Old and new release admission remain blocked while the anchor lags.
4. The independent anchor signer binds the new policy digest, bounds,
   epoch, both directory identities and prior anchor digest.
5. Anchor-advance durably publishes it. Both heads matching is necessary
   before accepting the new release.

Interrupted pending records use the same explicit recovery, quarantine and
sync commands, under the same ordered independent locks. No new
cross-filesystem atomicity or power-loss guarantee is asserted.

## Verification

`sh r29q/verify.sh` verifies source and artifact hashes, exact native
reconstruction and ELF security layout, and reruns all inherited suites,
all 55 R29-P anchor tests against the new executable, plus the dedicated
rollover tests. The test corpus includes a complete 32-epoch history,
multiple key reuse attempts, wrong markers and overlapping ranges,
interrupted boundary publication, final capacity exhaustion, interior
history gaps and real authenticated RC1/RC2 installation at epoch 32.

## Migration and security boundary

The first eight exact records are compatible, but the old R29-P gate
only scans eight epochs. **It must be retired from admission before any
rollover**; it does not enforce policy changes after epoch eight. The new
binary is a distinct entry point and does not automatically replace older
executables or protect against a caller deliberately invoking them.
The entry point must be pinned by the trusted deployment workflow.

An independent retained anchor detects rollback of just the policy journal
and vice versa. Restoring both to a matching earlier prefix remains outside
the protection scope. A malicious same-UID actor, hostile kernel, public
lab signing keys, hardware-backed monotonic state, production custody,
root rotation, capacity beyond 32 and physical acceptance are not solved
by this milestone. Lab generation numbers refer to metadata signing
generations of the unchanged frozen R29-L artifact, not new software
releases. No production acceptance promotion.
