# R23-K-S — native deployment distribution 1.0.0

**Lab verified, not production acceptance.** Separately versioned reproducible 180,030-byte gzip USTAR (256,000 expanded bytes; 13 files and 5 directories). Contains a 39,791-byte static native executable and unchanged 146,441-byte KP target archive. KQ and KR component bytes are pinned and sealed into executable memfds before same-PID dispatch. Six new native local operations (version, describe, four source guard extractors) make report interpretation and transfer authorization inputs usable without Python; no filesystem authority needed for those local operations. Ten existing selectors pass through unchanged. No new implicit mutation, cleanup or promotion. [Distribution](../r23ks/dist/) · [ABI](../r23ks/ABI.md).

## Verification

| Evidence | Result |
|---|---:|
| New parity/package/chroot case groups | 288 |
| Syscall authority checks | 7 |
| Retained prior case groups/checks | 4,665 |
| Total case groups/checks | 4,960 |
| Matched fresh process launches | 480 |
| Native executable bytes | 39,791 |
| C -O0 executable bytes | 47,704 |
| C -O3 executable bytes | 47,408 |

Three-way direct/native/C parity for existing selectors, all report record positions/states, wrong magic/reserved bits/status/mode/length, absent/unsafe guard, exact guard offsets, FD authority/arity/lock contention, failed output, exact sealed bytes for each command, all ten commands on real staged tree. External canonical release reproduction/negative extraction and manifest/member/mode verification. Separate stop probe of frozen KQ generates real partial stage; the packaged deployment tool retains it, restarts, retains and restores an exact stage and explicitly publishes. [Cases](../r23ks/run/cases.csv) · [Verify](../r23ks/run/verify.txt).

## Clean-room acceptance and inherited dependency findings

Actual minimal chroot in an isolated user namespace; no source, system libraries, procfs, shell or interpreter in root. Deployment CLI, inventory, native description/guards, explicit preservation/restart/restore/publication and published kit native verifier all passed. The external test launcher used host unshare/chroot and file input; the executable ran inside the minimal root with empty PATH. The test-only KQ interruption probe ran separately outside the package root to supply authentic residue.

**Downstream SDK dependency correction:** the installed SDK facade is a static ELF, but its embedded R23-E signed-admission children require the x86-64 system loader, libc.so.6 and libsodium.so.23. Signed install in the minimal chroot refused; adding those three files without procfs still refused because frozen R23-B profile verification uses /proc/self/fd. After supplying three libraries (2,596,384 bytes total, dereferenced local files) and mounting procfs only in a private PID/mount namespace, all 11 downstream SDK selectors passed in a fresh state parent. The failed states were preserved until the disposable test root was removed. Libraries are not part of the outer archive; separate system provisioning required. No claim that downstream SDK is dependency-free. This corrects the scope of KP's earlier static-runtime wording without changing its frozen bytes. Evidence [environment](../r23ks/run/environment.txt), [cases](../r23ks/run/cases.csv). Host is Debian 13 lab kernel 6.18.64, not physical Ubuntu 26.04.

## Matched comparison

C wrappers embed exactly the same KQ/KR native payloads and implement the same selection, memfd seals and local grammar. C is conventional comparator only; direct means executing the frozen underlying native program without facade. Two repeats, 20 rotating groups per workload, 480 total; fresh process wall time includes external FD harness and pipe input, setup/cleanup outside measured interval. Stage actual pinned archive, inspect exact staged tree, inventory exact stage plus partial retained slot. Output and namespace preservation checked.

| Workload | Direct ms R1 / R2 | Native facade ms R1 / R2 | C -O0 ms R1 / R2 | C -O3 ms R1 / R2 |
|---|---:|---:|---:|---:|
| Stage | 17.173 / 15.748 | 15.740 / 16.242 | 15.023 / 17.361 | 16.863 / 15.276 |
| Inspect | 4.530 / 4.698 | 4.559 / 5.013 | 5.266 / 5.137 | 5.254 / 5.042 |
| Inventory | 4.523 / 4.676 | 4.406 / 4.408 | 5.006 / 5.291 | 5.168 / 5.857 |

Native facade is 16.07% smaller than stripped optimized C wrapper, not counting C shared-library footprint. Native inventory is faster than both C wrappers in both observed repeats; stage is mixed, inspect faster than both C wrappers in measured repeats but slower than direct child. No universal speed/RSS advantage claim. [Raw timings](../r23ks/run/benchmark.csv).

## Next

R23-K-T proposed: independently byte-author an FD-native profile verifier that removes the inherited procfs requirement while preserving frozen profile contents and existing R23-B behavior as comparison; then evaluate integration separately. Dynamic signature dependency retirement, production signing, physical power-loss certification and production DBES/OS acceptance remain open. Exact outer checksum is not production authentication; cooperative stable namespace required. No automatic recovery beyond explicit previously verified operations.
