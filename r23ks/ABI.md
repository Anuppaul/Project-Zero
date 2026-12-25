# Project Zero deployment lab 1.0.0 — native command ABI

Linux x86-64 static executable `deploy-native`, exact one selector, no aliases or extra arguments.

| Selector | Authority | Input | Output |
|---|---|---|---|
| stage | FD3 | exact frozen KP gzip then EOF | KQ unchanged |
| publish | FD3 | ignored | KQ unchanged |
| inspect | FD3 | ignored | KQ unchanged |
| inventory | FD3 | ignored | 168-byte KR PZKR001 report |
| retain-0 / retain-1 / retain-2 | FD3 | 16-byte identity guard then EOF | KR unchanged |
| restore-0 / restore-1 / restore-2 | FD3 | 16-byte identity guard then EOF | KR unchanged |
| version | none | ignored | Project Zero deployment lab 1.0.0 + LF |
| describe | none | 168-byte KR report then EOF | five fixed status lines |
| guard-stage | none | 168-byte KR report then EOF | source record 0 guard |
| guard-retained-0 / guard-retained-1 / guard-retained-2 | none | 168-byte KR report then EOF | source record 2/3/4 guard |

FD0/1/2 open for all selectors. For ten dispatched commands FD3 must authorize an owned 0700 directory (read-only open or O_PATH); fstat is checked, FD3 CLOEXEC cleared, other FDs >=4 closed. Fixed component argv and empty environment. The exact pinned KQ or KR image is written to a memfd, set to mode 0500 and sealed with verified full mask 0x3f, then executed via execveat AT_EMPTY_PATH in the **same PID**, no external path lookup or wrapper process, no retry/fallback. Underlying child implements locking, deadlines, output, integrity and mutation policy; no extra wrapper lock.

Local selectors close inherited FDs >=3, block SIGPIPE, do not access the filesystem, never execute a component. Report consumers read exactly 168 bytes plus EOF, validate magic PZKR001+NUL, all five status values (0..3), zero reserved words, entirely zero absent records, and 040700 mode for EXACT/UNVERIFIED. Only after all records pass does describe emit exactly five lines, each one label (stage, published, retained-0, retained-1, retained-2), one ASCII space and ABSENT/EXACT/UNVERIFIED/UNSAFE with LF. Guard extraction emits exactly the selected 16 raw little-endian device/inode bytes; refuses ABSENT/UNSAFE. Report structural validation does not authenticate freshness, UID or contents; no local operation grants mutation authority. The live KR child independently checks current policy/identity and actual bits.

Exit 0 only after selected component returns success or full local output. Exit 1 on wrapper refusal or local error; dispatched exit/status and stderr pass through unchanged. An output error can leave partial bytes and, for mutation, already-moved data. Do not retry blindly. KQ/KR underlying ABIs: [KQ](docs/KQ-ABI.md), [KR](docs/KR-ABI.md) in package.

Deployment and inventory do not require dynamic libraries. The subsequently installed KP SDK signed-install workflow inherits R23-E dependencies on the x86-64 loader, libc.so.6 and libsodium.so.23; they are not bundled. R23-B profile verification also needs procfs at /proc/self/fd.

Requires kernel support for executable memfd with six seals, close_range, execveat, and existing component syscalls (pidfd, timerfd, renameat2, flock, fsync). Stable private caller namespace/cooperative lock. External distribution checksum trusted independently; not a production signature, general installer, physical durability proof or hostile namespace defense. No implicit promotion, cleanup, deletion, or slot eviction.
