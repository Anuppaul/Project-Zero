# R23-K-P · Versioned native lifecycle kit and release integration

**Result: lab verified.** Project Zero DBES / SDK lifecycle on Linux x86-64. [Package](../r23kp/dist/project-zero-sdk-lifecycle-lab-1.0.0-linux-x86_64.tar.gz) · [Checksum](../r23kp/dist/SHA256SUMS) · [Release descriptor](../r23kp/dist/release.json) · [ABI](../r23kp/ABI.md) · [Cases](../r23kp/run/cases.csv) · [Benchmark](../r23kp/run/benchmark.csv) · [Full verification](../r23kp/run/verify.txt).

Separate lifecycle lab kit 1.0.0, 146,441-byte reproducible gzip USTAR (471,040 B expanded, 15 regular files / 11 directories including root, 446,061 B member payload). SHA-256 `455838925bbe7f7b96d13e8ac15a618f622cc38992ce284ec20db4e358542dbc`. Exact existing 312,559-byte R23-K-O SDK facade, five component pins and eleven capability/ABI contracts, new 6,526-byte direct native installed-kit verifier, existing public lab PZSDK001 signed record (59,326 bytes, pinned exact hash), unchanged ABI docs, license/notice and compatibility manifest. External descriptor covers every member including manifest and verifier. Frozen R23-A original archive and child images remain unchanged.

## Native verification and distribution

Native verifier reuses independently pinned 965-byte scalar SHA-256 body from frozen R23-A, validates exact topology, owner/mode/single-link/length and hash of 14 files, including manifest, fixture and SDK. The remaining self file has exact metadata/size tested; its bytes are covered by the independently trusted external archive SHA/descriptor. No recursive self-authentication claim. No native runtime shared library, Python, compiler, assembler or crypto socket. Strict external packaging checks byte-identical canonical archive+descriptor+checksum before exclusive extraction; standard verified host tar installation tested as well. Distribution is not production-signed. External tar extraction is not a native transactional installer or crash-durable publication.

## Verification

171 new checks: 142 matched native/C-O0/C-O3 verifier cases, 16 external package integrity/reproducibility/extraction cases, 13 packaged-native runtime cases. One additional seccomp read-only check; 3,831 KO/KN/KM/KL/KK/KJ/KI regressions rerun = **4,003 total case/check units**. File mutations on each hash subject, exact size/mode/missing, directory mode/extras, link/symlink/FIFO, 48 sampled SDK bit mutations, FD authority/lock/output failure, explicit self-trust boundary test. Actual tar install into fresh private directory, execution from extracted binary paths with unrelated cwd and empty PATH; all eleven packaged lifecycle commands including actual signed install, activation/rollback, both recovery commands, inventory, quarantine and restoration/inspection. Installed kit remained byte/metadata unchanged. No physical chroot isolation claim; native code does not require source tree or runtime tooling.

## Measured comparison

360 matched fresh launches (two repeats × 20 groups × 3 workloads × 3 implementations). Independently implemented conventional scalar SHA-256 C verifier with same catalog and metadata conditions (C compiled for comparison only). Median wall milliseconds:

| Workload | Native R1/R2 | C -O0 R1/R2 | C -O3 R1/R2 |
|---|---:|---:|---:|
| Healthy full installed kit | 4.480 / 4.495 | 10.523 / 11.002 | 4.920 / 4.724 |
| Early reject | 1.828 / 2.233 | 2.561 / 2.763 | 2.462 / 2.531 |
| Late reject | 3.947 / 6.082 | 9.383 / 8.950 | 6.309 / 5.189 |

| Verifier executable | Bytes |
|---|---:|
| Native static | 6,526 |
| C -O0 dynamic stripped | 14,712 |
| C -O3 dynamic stripped | 14,688 |

Native verifier smaller and healthy median faster than C here. Late-reject second repeat optimized C faster; no universal performance claim. This compares **installed verifiers**, not entire SDK or package extraction. C dynamic dependencies excluded. Raw wall/CPU/wait4 RSS retained; RSS includes inherited pre-exec footprint, no memory advantage claim.

## Open gates

Trusted release checksum is not a production signature; existing lab record uses public test key. Fixed frozen profile and stable trusted private namespace; no hostile concurrent writer atomicity. Native archive admission/staging/installation, production signing, physical power-loss/Ubuntu validation, full SDK/DBES acceptance and OS remain open.
