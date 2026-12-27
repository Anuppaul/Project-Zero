# R28-AH same-session bundle ABI

Command: `session-capture.elf summary|profile seconds`, canonical deadline
1..3600 seconds. fd0 cookie, fd3 connected authorized blocking display, fd1
writable pipe/FIFO output, fd2 open. R28-Y descriptor and signal/child
supervision contract applies: no borrowed flag mutation, closes unrelated fds,
sealed exactly pinned strict-v8 producer and selected legacy native consumer,
pdeath SIGKILL, exact PID wait status, fixed absolute monotonic cutoff and
separate bounded cleanup budget.

Sequential native dataflow:
1. Producer writes into private kernel pipe. Only its read end is nonblocking.
2. Parent drains to private frame, capped at 65,520 bytes plus one-byte overflow
   probe. Capture EOF and exact raw producer status zero required.
3. Write capture into a fresh memfd, seal with F_SEAL_SEAL|SHRINK|GROW|WRITE,
   verify seal mask 15, rewind. Consumer fd0 is this sealed input. No display
   or arbitrary external paths granted. Consumer fd1 is private report pipe.
4. Require exact raw consumer status zero and report length 1..512. Construct
   unchanged v3 receipt, validate canonical semantics, parse captured source
   and compare report metrics (same native checks as R28-AG).
5. Construct exact PZWRPL01 proof. Stage the contiguous bundle in a new sealed
   memfd, rewind, and transfer via nonblocking splice and poll. The output
   pipe may be filled/drained under the deadline, with no mutation of borrowed
   flags. A failure after partial delivery leaves a prefix; discard on nonzero.

## Bundle structure

32-byte header, followed by exact receipt, raw CSV, and exact replay record.
All integers are unsigned little-endian.

| Offset | Bytes | Meaning |
|---:|---:|---|
| 0 | 8 | PZWSES01 |
| 8 | 4 | version 1 |
| 12 | 4 | selector (0 summary, 1 profile) |
| 16 | 4 | receipt length 129..640 |
| 20 | 4 | raw CSV length 0..65,520, multiple of 21 |
| 24 | 4 | replay length, exactly 128 |
| 28 | 4 | reserved zero |
| 32 | variable | exact PZWRCP03 receipt |
| 32+receipt length | variable | actual capture, fixed-width CSV |
| 32+receipt length+CSV length | 128 | exact PZWRPL01 replay record |

Total 289..66,320 bytes. No extra bytes. Native private frame 0x22000 bytes:
existing child/control offsets, v3 receipt at +800, proof at +f00, captured
source +1000..+10fff, contiguous bundle at +11000. Only captured/initialized
bytes are included. Frozen SDK component 101 write_all (<=65,536 per call),
ID 1 SHA-256; larger staging split at 65,536. No general-purpose CSV dialect.

Exit: 0 complete bundle transferred; 1 usage/authority; 2 source cap;
3 syscall/semantic receipt/staging/output/cleanup I/O failure; 4 deadline;
5 producer nonzero; 6 consumer nonzero; 7 source syntax or report mismatch;
130/143 supervisor cancel. No guarantee of complete output after failure,
durability, caller authenticity or physical witness. Same-session capture
is an execution property of this candidate, not authenticated provenance
of arbitrary bytes purporting to be a bundle.
