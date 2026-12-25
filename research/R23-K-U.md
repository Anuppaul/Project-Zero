# R23-K-U — procfs-independent native private stage

**Lab verified, isolated staging only.** The directly byte-authored 53,123-byte static coordinator retains the frozen KH admission, exact SCM_RIGHTS/TAR validation, fixed 33-file tree, metadata/readback, cleanup and timeout protocol. The original signed R23-B and R23-C tools are installed unchanged; a separate exact sealed R23-K-T (6,605 bytes) verifier executes with the held profile directory as FD3, no payload arguments, empty environment, no fchdir or procfs adapter. Layout tooling does not compile or assemble the native executable.

| Measurement | Result |
|---|---:|
| New case groups | 578 |
| Syscall authority/denial checks | 7 |
| Prior case groups/checks | 5,450 |
| Cumulative retained case groups/checks | 6,035 |
| Fresh matched launches | 320 |
| Frozen KH executable | 46,509 B |
| KU native executable | 53,123 B |
| C -O0 executable | 68,080 B |
| C -O3 executable | 68,064 B |

Four-way acceptance and refusal against the same independently checked signed fixture: exact 33 files, eight child directories, ownership, modes, link counts, bytes; FD3 authority, bad mode, umasks, output ENOSPC/EPIPE, every one of 256 envelope bytes mutated, 128 sampled payload bits, truncations, surplus and multi-bit mutations. Native probes exercise every directory/file/partial-write checkpoint, independent-verifier failure, cleanup residue, descriptor limits, real SIGKILL, post-write corruption, exact sealed KT image and held profile FD identity. Real user-namespace chroot lacks procfs entirely; no signature libraries refuses, after provisioning loader/libc/libsodium (2,596,384 B) frozen KH refuses while KU and both C comparators succeed and produce exact stage. Deny fchdir using seccomp: KU succeeds, KH refuses; deny openat2, memfd_create, execveat, mkdirat or recvmsg: KU refuses and preserves existing namespace. The external stopped-child harness uses PPid scanning because this lab's procfs does not expose task/children. [Cases](../r23ku/run/cases.csv) · [Verification log](../r23ku/run/verify.txt).

## Matched C comparison

Two repeats, 20 rotating groups per workload, identical record and FD setup, four implementations. C is an independently implemented conventional coordinator using scalar SHA-256 and the same pinned KG/KT executable seeds. C is dynamically linked, comparison only, not an all-C replacement of the embedded seeds. Wall includes process launch and external FD handoff; inspection and stage removal are outside timing. Median wall milliseconds:

| Workload | KH R1/R2 | KU R1/R2 | C -O0 R1/R2 | C -O3 R1/R2 |
|---|---:|---:|---:|---:|
| Healthy | 12.414 / 12.620 | 13.505 / 12.707 | 16.445 / 15.498 | 13.724 / 14.359 |
| Bad signature | 3.815 / 3.709 | 4.060 / 3.613 | 4.626 / 4.731 | 4.106 / 4.144 |

Healthy CPU medians (ms): KH 10.906/10.611, KU 12.009/10.389, C -O0 14.331/13.355, C -O3 12.313/12.129. KU is 21.95% smaller than stripped optimized C (excluding shared-library footprint) and 14.22% larger than KH. KU wall medians faster than both C variants in these four cells; KH faster on both healthy medians, mixed rejection. Wait4 maxRSS includes inherited external harness memory, not live runtime-only memory; no memory advantage claim. [Raw samples](../r23ku/run/benchmark.csv) · [Summary](../r23ku/run/bench-summary.txt).

## Boundaries and next

Stage creation only: no active state mutation, publication, sync or physical durability. Trusted stable namespace required; KT second name-open cannot provide atomic O_PATH reopen; malicious special-file swap may have side effects before identity rejection. Frozen signed tools and downstream lifecycle still retain procfs dependencies, and signature admission needs inherited trusted libraries. Production signing, physical Ubuntu/power-cut, hostile namespace and other release gates remain open.

Next proposed R23-K-V: integrate isolated KU verifier protocol into a synchronized private staging variant derived from KI, verify no-procfs chroot and synchronized recovery boundaries, preserve frozen KI/KH and signed tools. Full lifecycle and signature library retirement remain separate.
