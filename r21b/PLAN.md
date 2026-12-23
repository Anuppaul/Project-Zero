# R21-B crash-consistent single-object storage

Base 7d01804c0908057b64a5d132d67d26c700324819. Preserve R21-A and PZRF v1.
Use a caller-created dedicated directory, reserved current.pzrf and
.pz-pending names, cooperating writers serialized with directory flock.
Encode complete PZRF in exclusive temp, fsync temp, close, atomically
rename within directory, fsync directory. Recovery discards pending
under the same lock, syncs directory and validates current, never promotes
unpublished data. Read snapshot with O_NOFOLLOW, require regular file.
Statuses 0 success, 1 prepublication/read/validation failure, 2 publication outcome uncertain (rename attempted or final directory sync failed),
4 no committed object.
Native bytes only; conventional C comparison with same semantics, record
layout, CRC algorithm, contiguous frame writes and sync barriers.
Verify crashes by stopping/killing actual child at syscall boundaries;
fault injection across sync and rename. Process crash evidence is not
power-loss evidence. No claims for noncooperating writers or remote FS.
