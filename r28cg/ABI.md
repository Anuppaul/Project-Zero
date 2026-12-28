# Owner-controlled receipt recovery ABI

Two static literal Linux x86-64 executables. Both require FD0 opened **read-only** on the exact owner-selected regular mode-0600 single-link file, FD3 open on owner-controlled mode-0700 directory (not O_PATH), and explicit literal owner-quiescent argument. The operator must first stop/reap all writers and ensure no concurrent runner/publisher/recovery. This acknowledgment is not proof of quiescence; frozen predecessors have no shared recovery lock. No arbitrary names, overwrite, deletion, payload execution, automatic retry, or external runtime.

## dbes-receipt-quarantine capture|stage owner-quiescent
FD0 is candidate .pz-supervised.capture or .pz-receipt.stage. Checks owner, size 0..1048736, directory/name identity matching FD0's dev/inode/size/mode/nlink, fsyncs file and rechecks identity before moving it to the fixed corresponding .quarantine name via renameat2 RENAME_NOREPLACE. Checks moved identity and fsyncs directory, then checks again. Moves same inode without copying, deleting or interpreting its bytes. Does not promote any quarantined receipt.
- 0: moved exact selected inode; fsyncs succeeded.
- 1: bad arguments or FD admission.
- 2: source absent, name/identity mismatch.
- 3: archive collision, existing names preserved.
- 4: precommit I/O failure, no move by this invocation.
- 5: rename succeeded but identity or directory sync uncertain; inspect both names, do not blindly retry.

## dbes-receipt-confirm SELECTOR OBSERVED_EXIT|unknown-exit owner-quiescent
FD0 is existing receipt.pzrsup. Uses exact pinned CC verification with explicit final name/FD identity checks, then file fsync, same-buffer byte reread + EOF, identity recheck, directory fsync and final identity recheck. Never writes/renames/deletes file content. SELECTOR is the one of seven frozen CB selectors. OBSERVED_EXIT is independently obtained actual supervisor exit 0,10,11. If runner masked actual exit (e.g. exit 26), do NOT infer from receipt: use unknown-exit. In that mode the outcome determines an internal structural comparison value only.
- 0: structurally valid, matches supplied observed exit, file/directory fsync succeeded. Does not mean underlying operation succeeded if exit 10/11.
- 8: structurally valid and resynced, observed exit **UNBOUND**; not equivalent to 0 and not acceptance.
- 1: argument or FD admission refusal.
- 2: malformed or semantically invalid receipt.
- 3: input syscall or SHA failure.
- 4: final name absent or identity mismatch.
- 5: resync/reread failure or uncertainty.

Neither executable establishes provenance, trusted owner identity beyond local euid, actual observed-exit authenticity, power-loss durability, or safety against malicious same-UID concurrent pathname/content mutation. Do not use while a writer may be active. Archive names are never auto-scavenged. A directory fsync returning success is not a power-failure certification.
