# R28-AJ recovery ABI

Command: `bundle-resync.elf name expected-proof-hex`. Exactly two arguments;
name 1..64 ASCII alphanumerics, with dot/underscore/hyphen allowed after the
first character; expected proof exactly 256 lowercase hexadecimal characters.
Caller explicitly supplies readable directory descriptor 4, effective-UID
owned and not writable by group/other; O_PATH and non-directory refused.
All other descriptors are closed, no display, stdin, stdout or stderr
required. No filesystem path traversal or fallback. No signal-driven
deadline; synchronous filesystem calls may block.

1. Check directory and pin dev/inode. Descriptor-relative nofollow stat
   a single-link regular file of exact mode 0600, same owner/device, bounded
   size 289..66,320. Pin inode and size, open O_RDONLY|O_CLOEXEC|O_NOFOLLOW|
   O_NONBLOCK, compare the held file identity. A same-UID hostile namespace
   is not a security boundary; pre-open checks do not eliminate all races.
2. Read complete file to EOF, reject extra/truncated data, and independently
   validate frozen R28-AI framing, receipt semantics, exact fixed-width CSV
   and recomputed PZWRPL01 proof. Compare the embedded proof and the
   independently caller-supplied expected proof byte-for-byte.
   Canonical framing and SHA-256 bindings cover receipt and CSV, not
   authentication or a signed publisher identity.
3. Recheck file/name/directory authority. fsync held inode, fsync directory.
4. Rewind held inode, read complete bytes into a separate bounded frame,
   compare exact bytes with the validated original, recheck file,
   pathname identity and directory authority. No write or namespace
   mutation by this executable; reads can change atime.
   A change after the final check remains possible; no operation-wide
   exclusion of external writers is claimed.

Exit 0: exact expected bundle recovered and sync calls succeeded; 1:
usage/authority; 3: pre-sync I/O; 9: invalid/missing/unadmitted file or
proof; 8: sync/post-sync check failure, durability remains uncertain.
A killed process is not a successful recovery; retry with independently
established proof. No claim that a file discovered after actual power loss
is intact unless it passes subsequent checks. Privileged/same-UID attackers
and untrusted storage outside the bounded assumptions are not covered.
