# R29-F — Authenticated native anchor recovery

The R29-E transition manager exposed an effective pending anchor through
`snapshot`, but could only finalize it as a side effect of a later signed
mutation. R29-F adds `recover-anchor` to the new native
`dbes-transition-recovery` executable. The caller supplies the exact existing
192-byte signed effective anchor on stdin followed by EOF, not a new signing
key or a new transition. The command uses the same private FD3 managed
directory, FD4 anchor directory, cooperative nonblocking leases, keyring and
anchor authentication, release-signature and active profile verification.

It admits only an effective pending anchor or an exact already-committed
anchor with no pending residue. It reopens the selected record without
following links, compares the saved device/inode/metadata and rereads its
exact contents. It fsyncs the anchor file and the managed parent before
publishing pending via renameat2 (no-replace if committed absent). It verifies
the destination identity and absence of the pending name, fsyncs the anchor
directory, then returns exactly the supplied anchor record on stdout. In the
already-committed case no rename occurs; the sync/check sequence is identical.

- Exit 0: exact 192-byte acknowledgment after checks and sync.
- Exit 1: refusal or I/O failure; no successful acknowledgment. A failure
  after rename or during output may leave a committed anchor (or partial
  acknowledgment); discard incomplete output, inspect snapshot, retry with
  the same exact signed anchor.
- Stale/unselected pending residue is refused rather than automatically
  deleted. Existing keyring/state generations, their file identities and
  release trees are not changed by recovery. No additional signature minted.

## Native byte provenance

The original R29-E binary is pinned and unchanged. Literal machine-code
extension of 706 bytes fits its remaining RX padding; only two existing
selector/dispatch branch sites and the RX segment size fields are changed.
The ELF remains 69,808 bytes, with the original libsodium dependency,
non-executable stack and no W+X segment. The external Python layout packs
displacements and ELF fields; no compiler or assembler is used. All 13 prior
commands remain.

## Cloud verification

```sh
./r29f/verify.sh
```

Requires x86-64 Linux, libsodium.so.23, Python cryptography for the public
laboratory oracle, process-local seccomp filter admission, and the frozen
native RC1/RC2 deployers and archives. 34 inherited R29-E check groups replay
on the new executable plus 33 new recovery groups. Actual native bootstrap,
activation, keyring update and rollback are interrupted at anchor rename
using a process-local syscall EIO filter; resulting committed/pending
records are then recovered by executing the new selector. Additional
faults exercise file fsync, parent fsync, rename, anchor-dir fsync after
commit and lost acknowledgment; scope includes exact-retry checks.

All tests use disposable private lab directories and public laboratory
keys. This is cooperative local recovery, not hostile same-UID protection,
a proof of storage power-loss durability, independent audit, or production
trust. The unchanged inherited R29-D 683-group suite is not newly replayed.
Existing stale pending artifacts and coordinated rollback remain outside
the new command's recovery contract.

[Observed results](observation.json) · [Pinned source hashes](SOURCE-SHA256SUMS)
