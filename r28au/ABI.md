# R28-AU native envelope publication ABI

Invocation: `envelope-publish.elf name token raw-wait-status output-name`.
Arguments and FD0/1/4/5 follow [R28-AT](../r28at/ABI.md).
FD6 must be a distinct readable owner directory, not group/other
writable; output-name follows the same 1..64 ASCII basename grammar.
No path fallback. No runtime subprocess; closes unrelated FD7+.
R28-AT exact envelope admission and context checks precede any
staging or name lookup in the output directory.

1. Check output directory held identity and permissions, refuse an
   existing name (including symlink or FIFO).
2. Open anonymous O_TMPFILE O_RDWR|O_CLOEXEC under FD6, fchmod 0600,
   verify owner, zero size/link count and device, pin inode.
3. Write exact bounded input bytes; reject a partial or failed write.
   Verify held identity, mode, owner, length, link count and exact
   pread (one-byte beyond valid maximum) with metadata checks.
4. fsync anonymous inode and repeat checks. Atomic linkat
   AT_EMPTY_PATH without replacement. No remove or replace after link.
5. Recheck directory, held and named inode, mode, owner, count and
   exact reread; fsync linked file, recheck; fsync directory, recheck.
6. Output exact canonical R28-AT consistency JSON only after the
   completed sync/check sequence. Exit 0 for successful recovery
   content, 10 for non-success content. Both denote publication
   of evidence, not a newly executed recovery.

| Exit | Meaning |
|---:|---|
| 0 | Completed sync/checks and report for successful recovery envelope |
| 10 | Completed sync/checks and report for non-success envelope |
| 1 | Invalid argument/descriptor/authority |
| 3 | Prelink I/O or check failure |
| 7 | Existing or competing output name, no replacement |
| 8 | Post-link uncertainty; preserve remaining evidence |
| 9 | Malformed or internally inconsistent envelope |
| 13 | External context mismatch before staging |
| 14 | Final report write failure after completed publication checks |

A crash may leave a fully linked file even without normal exit; do
not infer durability from mere existence. No automatic cleanup or
retry, no signature or authenticated caller wait status, no target
recovery or current state check. Report delivery may expose a prefix;
blocking input/output and filesystem operations have no hard deadline.
Checks detect observed mutation, not mandatory exclusion or an atomic
snapshot; a concurrent writer can act between or after checks.
Local lab filesystem and kernel support only; AT_EMPTY_PATH may
require authority unavailable on other hosts. No permission bypass,
fallback or promise about remote filesystem failure semantics.
Physical crash/power-loss and external filesystem acceptance remain
unverified.
