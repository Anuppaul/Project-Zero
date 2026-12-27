# R28-AI ABI

`bundle-publisher.elf summary|profile seconds name`: inherits the R28-AH
canonical 1..3600-second deadline, fd0 cookie, fd3 connected authorized blocking
display, open fd1/fd2 (no output); fd4 is an explicitly supplied readable
directory, owned by effective UID, not group/other writable. Name is 1..64
ASCII letters/digits, then additionally dot, underscore and hyphen. No paths.
No unrelated descriptors are retained; children do not receive fd4.

Native strict-v8 and exact pinned consumer capture workflow is unchanged.
Construct byte-for-byte R28-AH PZWSES01 bundle (289..66,320 bytes; exact 32-byte
header, v3 receipt, up to 65,520 source bytes, 128-byte replay record).
Create O_TMPFILE on fd4, enforce mode 0600, verify same device, zero initial
size/link count and pin inode. Perform complete bounded writes (at most two
calls to frozen write_all), sync file, validate size/shape/identity, check
deadline and cancellation, then linkat(AT_EMPTY_PATH) without replacement.
Validate named inode, sync file and directory, revalidate. Never remove or
replace a published name on failure. Post-link sync is attempted even if a
cancel is pending; synchronous kernel filesystem calls cannot promise a hard
wall-clock cutoff. A same-UID concurrent writer is not a security boundary;
integrity checks are unkeyed. Filesystem must support these syscalls; no
fallback. No physical power-loss test.

Exit: 0 complete sync sequence; 1 usage/authority; 2 source cap; 3 pre-link
I/O or cleanup failure; 4 deadline; 5 producer failed; 6 consumer failed;
7 existing/competing name; 8 post-link uncertainty; 9 source syntax/report
mismatch; 130/143 supervisor cancel. A crash may leave an already-linked
complete file. Do not treat status 8/crash as durable acceptance.

`bundle-inspect.elf`: stdin exact bundle to EOF, stdout exactly 128-byte
recomputed replay proof on success. Validate header and bounds, selector,
canonical v3 semantics, fixed CSV syntax and aggregates, independently
recompute and compare all digest/proof bytes; no path or display descriptor
required. Exit 0 valid, 1 malformed/mismatch, 3 I/O failure. This is content
consistency, not signature, publisher authenticity, durable commit or witness.
