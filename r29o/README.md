# R29-O — Native distribution trust lifecycle

Adds a distinct root-signed distribution policy journal to authenticated
execution of the frozen R29-L release. The R29-M standalone authenticator
and R29-N gate remain unchanged. The new entry is a distinct ABI and
requires a private trust-directory descriptor in addition to release
and manifest descriptors. There are no production secrets.

| Artifact | Bytes | SHA-256 |
|---|---:|---|
| Static `dbes-dist-trust` | 18,526 | 9e43dfc0e08a246ea3b3b1fa2d650605c6ac4d1e60a851392b503273aa8de655 |
| Embedded dynamic checker | 16,560 | 84f05432e95ffb0a14fd7f08896ef535f517714774dfb9365c06ee27fdeabb41 |
| Initial lab policy | 312 | 26054e09dc4878bee8dde4cd2269fdbfc18a0e8c4facb61065ea360c3cc86393 |

Native literal instructions, external byte packing only. Sealed checker
exec with empty environment; trusted libsodium.so.23 for Ed25519 and
pinned SDK native SHA-256. R29-N's captured candidate, sealed memfd
rehash and same-FD exec are retained (distinct candidate FD12, requires
descriptor limit permitting FD12).

## Trust journal ABI

All commands require valid FD0–2 and ordinary open authority FDs.
The cooperative private mode-0700 trust directory is a dedicated
owner-controlled authority. An exclusive nonblocking lease is obtained
on its independent descriptor; for authenticated run the lease remains
held until execveat. Running releases are not retroactively revoked.

| Command | Descriptors/contract |
|---|---|
| `trust-init` | FD3 trust dir; FD4 proposed policy file; no existing epoch |
| `trust-update` | FD3 trust dir; FD4 proposed policy file; next epoch only |
| `trust-status` | FD3 trust dir; validate whole journal and emit latest policy |
| `trust-recover` | FD3 trust dir; recover exact root-signed pending next epoch |
| `trust-quarantine` | FD3 trust dir; preserve owned mode-0600 single-link pending file in absent quarantine name |
| `trust-sync` | FD3 trust dir; verify committed chain, fsync records and parent |
| `verify` | FD3 release, FD4 manifest, FD5 trust dir |
| `run rc1|rc2 COMMAND` | FD3 release, FD4 manifest, FD5 trust dir, FD6 managed directory |
| `run bootstrap install|verify` | As above, FD6 control directory |
| `run bootstrap resync|recover-stage|quarantine-stage owner-verified-quiescent` | As above, FD6 control directory |
| `run bootstrap launch SELECTOR` | FD6 control, FD7 managed, FD8 anchor |

Run selectors and downstream behavior are those of R29-N/R29-L. The
candidate and manifest FDs and trust authority are not passed to the
release. Gate refusal returns 1, preparation/launch I/O failure 4
(or native downstream exit). Trust commands return 0 and latest
312-byte policy, except quarantine returns `QUARANTINED\n`.
A pending name blocks verify/run and ordinary administration; explicitly
recover or quarantine it. Trust files are fixed `.distribution.1` through
`.distribution.8`, mode 0600, owned by caller with one link, no symlinks.
The 8-epoch bounded lab journal is append-only, requires contiguous
root-signed records and never overwrites prior epochs. All records
are revalidated on admission. It refuses ninth epoch rather than wrap.
Pending publication uses exclusive creation, fsync, root-signature
and transition revalidation, no-replace rename and parent fsync.
On ambiguous failure, inspect status first; use `trust-sync` if committed,
otherwise `trust-recover` if exact, or quarantine incomplete residue.
Quarantine never deletes and only syncs the parent namespace, not
arbitrary partial content.

## Root-signed policy encoding (312 bytes)

80-byte header: `<8sIIQQQ32sQ` = magic PZTRUST1, schema 1, signed
body bytes 248, epoch, minimum release generation, maximum authorized
generation, full previous policy SHA-256 (zero at epoch 1), reserved zero.
Three 56-byte slots `<II16s32s`: state 0 empty, 1 active, 2 revoked;
reserved zero; ID = first 16 SHA-256 bytes of public key; 32-byte
Ed25519 key. Empty slots are all zero. Signature = 64 bytes over the
248-byte body. The pinned distribution policy root is distinct from
release delegates and signed DBES state/anchor keys.

Epoch advances by exactly one, first epoch floor/ceiling both 1,
bounds nondecreasing and floor <= ceiling. Occupied slots keep their
exact key and ID; only empty-to-active and active-to-revoked transitions
are permitted, revoked slots remain tombstones. Duplicate keys/IDs,
no active signer, wrong previous digest or invalid signature refuse.
Manifest signature must be from an active slot in the latest policy,
with generation inside the root-authorized range. The exact R29-M
frozen artifact profile is otherwise unchanged; only generation and
signer ID can vary. Lab generations 2/3 are signed metadata reissues
of the identical R29-L bytes, not new software payloads.

## Trust scope

This protects against replay/downgrade below the latest **trusted**
journal floor and against revoked signers. Floor increases require a
root-signed update; accepting a higher generation does not itself raise
the floor. The journal is not an independent rollback-resistant anchor:
whole-journal rollback or removal of a valid suffix by someone able
to write the trusted directory cannot yet be detected. No production
authority, secret signing key or hostile same-UID/kernel guarantee is
claimed. In particular the older standalone R29-N gate is not governed
by this new journal; the caller must choose and independently trust
R29-O to enforce this policy. External anchor and longer-lived key/
journal policy are future work.

## Verification

```sh
./r29o/verify.sh
```

480 inherited groups replayed on their existing artifacts plus 58 new
native trust groups. Actual root-signature checks, A/B overlap,
A revocation, C rotation and B revocation, lower/future generation
refusals, invalid chain/slot/key and path cases, interrupted policy
publication/recovery/quarantine/resync, complete bounded journal, and
authenticated RC1/RC2 deployment and the distinct signed DBES lifecycle
under the rotated delegate. Real ext4/tmpfs. All lab signing seeds are
publicly reproducible external fixtures; no private production key
is distributed. No power-loss or physical desktop acceptance claim.
