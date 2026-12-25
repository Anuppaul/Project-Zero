# PZDBAC01 — authenticated lab activation ABI
Linux x86-64 exact R28-A candidate. One static native executable, `dbes-activate`, no compiler/assembler/interpreter or runtime external library. Use R28-B to stage/publish first. This is one-release lab activation with rollback to inactive, not a two-version update or production signing system.

## Authority
FD 3 is an already-open, owned mode-0700 private directory, the same R28-B parent. FD 4 is an independently provisioned sealed memfd containing exactly 32 secret bytes. Required seals: SEAL, SHRINK, GROW, WRITE. The key must come from an independent authorized caller, not the release archive or request. Never put the key in the repo, argv, environment, pointer, output or manifest. The native manager disables process dumps before reading it, closes FD4 after reading, closes inherited FDs >=5 and uses a fresh parent directory description with nonblocking exclusive flock. Linux prctl, memfd, seals, close_range, execveat, renameat2 and directory fsync required. This is not a hostile caller or same-UID adversary boundary: caller must control parent, namespace, launcher binary and key provisioning. No guarantee for swap, kernel compromise or key exposure to a malicious authority holder. The test oracle creates fresh ephemeral random keys, not a production trust root.

## Fixed state and record
Committed basename `.pz-dbes-active-v1`; reserved scratch `.pz-dbes-active-pending-v1`. Exact 120-byte little-endian record (no trailing bytes):
| Offset | Field |
|---:|---|
| 0 | 8-byte magic PZDBAC01 |
| 8 | u64 generation, 1 through 2^63-1 |
| 16 | u64 active flag, 0 inactive / 1 active, equals generation parity |
| 24 | u64 parent device |
| 32 | u64 parent inode |
| 40 | u64 target device (zero inactive) |
| 48 | u64 target inode (zero inactive) |
| 56 | 32-byte exact R28-A compressed SHA-256 |
| 88 | 32-byte HMAC-SHA256 of bytes 0..87, keyed by FD4 secret |

The independent authority prepares this exact record (external signing/testing tooling allowed; see test.py's body/sign/record oracle). Each command checks the previous committed HMAC and canonical fields, parent identity and exact next generation; the full tag comparison accumulates XOR before branching. No pointer supplied by the archive. No key material output. No public-key signature or third-party key certification; a holder of the symmetric key can authenticate records. Initial absence is generation zero (unauthenticated empty observation). Deletion/replacement of authenticated state by an uncooperative writer can evade generation tracking: no external monotonic anchor, no adversarial replay protection against filesystem rollback.
 
## Commands
Exactly one argument. FDs 0–4 required. Stdout below; exit 1 on wrapper refusal (including malformed input or failure), exit 0 on successful state operation. Core commands propagate the actual executed Core's exit and output.

| Command | Input and effect |
|---|---|
| status | No stdin consumption. Returns exact authenticated committed record; active additionally requires exact published tree and root identity. Initial absence returns ASCII EMPTY + LF. |
| activate | Exactly next authenticated active record from stdin then EOF; prior inactive; exact published candidate, full 89-file/28-directory native verification, parent/target identity. Writes committed record and returns it. |
| rollback | Exactly next authenticated inactive record from stdin then EOF; prior active. No need to read current target, so corrupted/missing current release can be deactivated. Returns committed record. Does not delete or repair release. |
| core-version / core-catalog / core-build / core-inspect | Existing authenticated active state required; strict full published tree verification and exact root identity. Core is reread, hash checked, copied to a sealed executable memfd, execveat with fixed selector and empty environment, FDs >=3 closed on exec. Core receives unchanged stdin, stdout and stderr. No caller path or arbitrary command. |

Pointer mutation: after authenticated next record passes validation, an existing reserved scratch may be removed only if owned single-link regular mode 0600 and at most 120 bytes, followed by parent fsync. Unsafe scratch refuses; namespace is reserved. Create scratch exclusively 0600, write, fsync, close, check same inode; recheck committed name absent or same metadata identity; initial rename no-replace, subsequent atomic rename over validated old record; verify new identity and fsync parent before acknowledgment. No unacknowledged mutation assumed undone. After kill/sync error, read status (active corruption may prevent status; rollback still accepts valid next record); repeat only if previous generation is still committed. Old authorized token cannot commit again against an intact newer state. No automatic repair/deletion of release. Filesystem calls and stdin are not hard-deadline bounded. No physical power-loss evidence.

The active Core launch is an admission snapshot: lock is released as executable replaces manager, and sealed bytes cannot subsequently change. Rollback blocks future launches through this manager; does not kill already admitted processes or prevent an owner executing the published ELF directly. Chroot fixture deliberately authorizes FD3 outside chroot; not a claim that this FD is sandboxed.
