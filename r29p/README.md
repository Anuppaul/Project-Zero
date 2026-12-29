# R29-P — Independently anchored distribution trust

A distinct native gate extends R29-O with a separately retained, independently
signed, directory-bound anchor journal. A valid but older trust journal cannot
authorize release execution while the newer anchor remains intact. No
production secrets or physical-desktop certification are involved.

| Artifact | Bytes | SHA-256 |
|---|---:|---|
| Static `dbes-anchored-trust` | 22,980 | 70f0784eef8bcf17b2281e19053b64f405e35bdebb2477b0214ccfefb68c2d5e |
| Embedded dynamic `dbes-anchor-checker` | 20,656 | 0a84de6257773ffa189634e7c862bec3362c0b7abf3933173044a1634c0bafc3 |

Runtime is literal x86-64 machine code, packaged by external byte layout
tools; no compiler/assembler. It retains the R29-N sealed same-FD execution
and pinned native SHA-256, with trusted libsodium.so.23 for Ed25519.
Python is only external fixture signing, layout and verification.

## Authority ABI

All commands require FD0–2. Both authority directories are private
mode 0700, distinct by device/inode, and independently locked (exclusive,
nonblocking, trust first). Admission and execution hold both leases until
exec. Already-running releases are not retroactively revoked.

| Command | Inputs |
|---|---|
| trust-init, trust-update, anchor-advance | FD3 trust dir, FD4 distribution anchor dir, FD5 proposed signed record |
| trust-status, trust-recover, trust-quarantine, trust-sync, anchor-status, anchor-recover, anchor-quarantine, anchor-sync | FD3 trust dir, FD4 distribution anchor dir |
| verify | FD3 release, FD4 manifest, FD5 trust dir, FD6 distribution anchor dir |
| run rc1/rc2 COMMAND | Same as verify, FD7 managed dir |
| run bootstrap install/verify | Same as verify, FD7 control dir |
| run bootstrap resync/recover-stage/quarantine-stage owner-verified-quiescent | Same as verify, FD7 control dir |
| run bootstrap launch SELECTOR | Same as verify, FD7 control dir, FD8 managed dir, FD9 existing DBES state anchor dir |

The downstream selectors remain those of R29-N/R29-L. The candidate
is executed from sealed FD16; sufficient descriptor limits are required.
Old R29-O and R29-N entry points remain distinct, unmodified interfaces
and must not be substituted if anchored enforcement is required.

## Independent anchor record

208 bytes: 144 signed body followed by 64-byte Ed25519 signature.
Little-endian body format `<8sIIQQQQQ32sQQ32sQ`:

| Field | Offset |
|---|---:|
| Magic PZDAN001, schema 1, body length 144 | 0, 8, 12 |
| Epoch | 16 |
| Trust device and inode | 24, 32 |
| Anchor device and inode | 40, 48 |
| SHA-256 of complete matching signed policy | 56 |
| Minimum and maximum release generation | 88, 96 |
| SHA-256 of previous complete anchor (zero at genesis) | 104 |
| Reserved zero | 136 |

The pinned anchor public key is distinct from the distribution policy root,
release delegates and existing state anchor keys. Its deterministic private
fixture is public lab data, not a production credential. Anchor records must
be generated for the actual directory identities; copied records elsewhere
will not authorize. The native gate validates every record in both chains,
not merely the newest one. Both journals retain a bounded eight-epoch
history. Committed records are owned mode 0600 single-link regular files,
with no symlink following. Epoch names are .distribution.1–8 and .anchor.1–8.

## Two-domain transaction

1. With matching committed heads and no pending records, trust-init or
   trust-update durably appends exactly one authorized policy (including
   recovery if needed).
2. Until the matching independently signed anchor is published, verify and
   run refuse both old and new manifests.
3. Anchor-advance validates the next anchor against the actual complete
   policy chain, synchronizes trust files and parent before anchor publication,
   and creates the anchor via exclusive pending, sync, revalidation,
   no-replace rename and parent sync. Only then are matching heads usable.

Trust commands return the 312-byte policy; anchor advance/recover/status/sync
return the 208-byte anchor. Quarantine returns QUARANTINED followed by newline.
Refusal returns 1; outer preparation/launch I/O failure 4 or the downstream
native exit. Pending .distribution.pending or .anchor.pending blocks normal
admission. Explicit recover accepts only exact valid next records; quarantine
preserves partial owned residues in the respective absent quarantine name.
Trust-sync can synchronize a committed policy one ahead with no pending;
normal status requires matching heads. Anchor-sync requires matching heads.
After uncertain commit, inspect both journals without mutation, identify
the actual heads, then use the relevant recovery/sync operation. Never
overwrite committed files. This is fail-closed coordination, not an atomic
cross-filesystem transaction.

## Qualification

Run `sh r29p/verify.sh` from the repository, using ext4 and tmpfs on
Linux x86-64 with the inherited lab dependencies. It checks frozen source
and output hashes, reconstructs exact binaries without compiling, checks
ELF layout and reruns 538 inherited and 55 new test groups (593 total).
New tests include independently signed malformed fields, valid suffix and
whole-journal rollback, root-signed fork, directory copying, locks and
link attacks, rotated delegate RC1/RC2 execution and authenticated Core
lifecycle, injected rename/write/fsync errors and real ext4/tmpfs separation.

## Boundaries

This protects one retained authority against rollback of the other, not
against coordinated rollback of both to an earlier matching pair. The
directories are cooperative owner-controlled authorities, not a TPM or
external monotonic service. Same-UID malicious writers, kernel compromise,
real power-loss durability guarantees, production signing/key custody and
physical desktop acceptance are not certified by these lab tests. An
unanchored suffix that is removed can leave the previous effective epoch
intact. Bounded epoch/key-slot exhaustion still needs explicit lifecycle
design; no silent wrap or trust-root rotation is implemented.
