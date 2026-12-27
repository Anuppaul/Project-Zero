# R28-AQ — Native guarded recovery outcome reporting

Bounded cloud candidate: 9,285-byte literal static Linux x86-64 ELF.
R28-AP guarded recovery logic retains exact PZWPLAN1 token admission,
exclusive dual-directory leases, independent proof, four ordered
syncs and final full-byte reread. New explicit 208-byte PZWOUT01
outcome record binds the supplied token, basename, actual directory
identities, operation status and attempted/completed/checked phase
counts with SHA-256 over all preceding bytes.

36 candidate groups: 26 outcome/admission/fault/race/sink groups, four
actual private Xorg workflows, six installed native author groups.
An independent Python oracle checks the complete record byte for byte.
Actual sync barriers distinguish syscalls denied from successful syncs
whose subsequent evidence check fails; final read failure remains
uncertain even if every sync was checked. Actual FIFO, full kernel pipe,
closed pipe, output-write barrier and SIGKILL tested. Exclusive leases
remain through complete output write when both were acquired.

No runtime interpreter, compiler, assembler, child process or target
creation/deletion/replacement. Output failure has explicit status 14;
missing output or process crash does not prove zero syncs. Records are
unkeyed, not signatures or durable/authenticated event logs. No atomic
exclusion of uncooperative writes or physical durability promotion.

Run `./r28aq/verify.sh` (private namespace, kernel seccomp notification,
flock, Xorg and existing lab dependencies required). Use `--new-only` to
skip frozen replay and `--require-external` for non-promoting status 3.
See [ABI](ABI.md).
