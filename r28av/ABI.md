# R28-AV native stored-envelope inspection ABI

Invocation: `envelope-inspect.elf name token raw-wait-status stored-name`.
Name/token/raw status and FD1/4/5 follow [R28-AT](../r28at/ABI.md).
FD6 is an explicitly held readable owner directory, distinct from
FD4/5, not group/other writable. Stored-name same canonical 1..64
ASCII basename grammar. No path fallback; inherited stdin unused
and closed, no unrelated FD7+ retained.

1. No-follow named stat under FD6; missing name distinguished.
   Require exact regular mode 0600, effective UID, same device,
   link count one and length 337..848. Pin dev/ino, nlink, mode,
   uid/gid, size, atime, mtime and ctime (seconds and nanoseconds).
2. Open read-only with O_NOFOLLOW|O_NONBLOCK|O_NOATIME|O_CLOEXEC;
   compare held and named metadata to initial pin and recheck
   output directory authority. No O_NOATIME fallback.
3. Bounded pread of 849 bytes at offset zero; exact pinned length
   required. Recheck held/named metadata and directory.
4. Independent R28-AT envelope admission, including exact
   reconstructed canonical JSON, outer/inner SHA-256, pinned image
   identities, raw statuses and original recovery context.
5. Recheck, independently pread again, compare exact bytes and
   length, then recheck metadata and all three directory authorities.
   Require all observations to agree.
6. Emit canonical JSON with fields `inspection` (stored-envelope-consistent),
   `stored_name`, `stored_device`, `stored_inode`, `stored_bytes`,
   and `envelope` (nested exact R28-AT consistency object).
   Device and inode are unsigned 64-bit decimal.

| Exit | Meaning |
|---:|---|
| 0 | Stored successful outcome envelope consistent |
| 10 | Stored non-success outcome envelope consistent |
| 1 | Invalid invocation/descriptor/directory authority |
| 3 | I/O or report delivery failure |
| 7 | Initially absent stored name |
| 8 | Changed or indeterminate stored file/directory observations |
| 9 | Invalid initial file shape or malformed/inconsistent envelope |
| 13 | External historical recovery context mismatch |

No target access or invocation, sync, flock, link, unlink, chmod or
automatic repair. Require matching exit and complete report. A
failed output write can expose a partial report. No hard time
deadline for blocking kernel I/O. Stat fields and bytes are sampled
observations, not an atomic snapshot or malicious writer exclusion.
The reported inode is the one observed by this inspection, not
proof of original publisher inode. A same-byte replacement before
inspection can be admitted as new identity. Preflight and no-follow
open prevent ordinary special-file access; an adversarial race to
a device node is not a hostile-filesystem security sandbox.
O_NOATIME requested and verified in lab, but no guarantee about
arbitrary remote filesystem behavior. No persisted publisher wait
status, authenticated origin, proof of sync completion, or physical
power-loss survival. External gates remain open.
