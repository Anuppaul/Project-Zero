# R29-I — Native transition-manager distribution and sealed launch

Self-contained static Linux x86-64 `dbes-transition-bootstrap` embeds the
exact frozen R29-H native transition manager. The installer writes one fixed
mode-0500 file in an exclusive mode-0700 stage, verifies its complete bytes
and metadata, syncs the file/tree, atomically publishes with no-replace
rename and syncs the parent. It never downloads or accepts arbitrary release
payloads. The bootstrap itself is static; the embedded R29-H manager
continues to require the existing system dynamic loader and libsodium.so.23.

| Artifact | Bytes | SHA-256 |
|---|---:|---|
| Native bootstrap | 74,051 | 335ae4df28b5abc1a1e568192a3bdaf14eea199eb8eccd256d0159ce278696bf |
| Embedded transition manager | 69,808 | ca4b0eb4476bf2e5c205921da27e993b2d0fbbb4158e344bbf05394229dcb7f9 |

## Native ABI

All commands require FD3 = existing caller-owned mode-0700 control parent,
non-O_PATH, with an independently opened cooperative exclusive nonblocking
lease. Fixed names: `.pz-transition.stage`, `transition.ready`, and
`transition.ready/dbes-transition-safe`. The ready tree must contain only
the exact manager. Existing stage or conflicting ready name is refused.

- `install`: stage and publish exact embedded bytes.
- `verify`: read-only exact installed tree verification.
- `resync owner-verified-quiescent`: verify and sync the committed tree and
  control parent, including after an uncertain postcommit result.
- `launch SELECTOR`: additionally FD4 = private managed parent, FD5 = private
  anchor directory. All three caller directories must be distinct, and the
  installed tree must not be managed/anchor authority. Verify the installed
  image, capture the exact bytes, copy them into a sealed executable memfd
  and check the full seal mask before launch. Pass only the managed and
  anchor descriptors as R29-H FD3/4, standard I/O, a fixed executable name
  and exactly one selector; execveat with the empty environment. The
  control lease is released before the sealed execution. The manager
  independently admits and locks managed/anchor authority. Its existing
  selector and signed request/response ABI are unchanged.

Bootstrap exits 0 on success, 1 usage/admission, 2 conflict, 3 absent or
invalid installed tree, 4 I/O/launch failure, 5 uncertain committed install,
40 busy lease, 41 lease setup failure. Successful launch replaces the process;
the manager's exit and stdout then follow its own ABI. Precommit stage
residue is preserved, not automatically deleted. Use a new disposable
control parent for retry or perform explicit reviewed recovery; resync
addresses only a committed exact installation.

This is exact digest-pinned local distribution, not a new package-signature
trust root. The embedded manager verifies existing signed release-state,
keyring and anchor records using public laboratory identities. Direct access
to the installed executable is not forbidden, the system loader/library are
trusted, and unrelated hostile same-UID modifications are not included in the
cooperative locking model.

## Cloud verification

```sh
./r29i/verify.sh
```

Requires x86-64 Linux, executable memfd/sealing, libsodium.so.23, Python
cryptography for the external public-lab oracle, process-local seccomp
filters, ext4 checkout and tmpfs at /dev/shm. The 148 inherited R29-E/F/G/H
groups replay against the frozen manager. 48 new groups use the actual
native installer and sealed launch, including installed RC1/RC2 lifecycle,
Core build/inspect, safe revoke/rekey, injected I/O failures, exact install
resync and a real separate-device ext4 managed / tmpfs anchor test. No
compiler/assembler, no Python at runtime, no new native library dependency.

The 683 historical R29-D groups are not newly replayed; no production
signing, independent review, hostile same-UID or physical power-loss claim.

[Evidence](observation.json) · [Source pins](SOURCE-SHA256SUMS)
