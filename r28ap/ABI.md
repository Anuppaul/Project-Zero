# R28-AP guarded recovery ABI

`guarded-recover.elf name token`: exactly two arguments after argv0.
Name 1..64 canonical R28-AK ASCII basename; token exactly 64 lowercase
hex characters from R28-AO matched retry-resync entry. FD4 readable
explicit bundle directory, FD5 distinct readable independent authority
directory; both effective-UID owned, not group/other writable. No
stdin/stdout protocol, no display/cookie. Exit status only; closes
unrelated descriptors. Same R28-AN exclusive nonblocking flock protocol,
fresh private open file descriptions on both inode authorities, held
through exit, never converts or unlocks borrowed descriptors.

Under both exclusive leases:
1. Independently admit exact PZWAUT01 journal, pin nofollow read-only
   single-link 0600 inode; pin canonical bundle similarly.
2. Construct exact R28-AO 504-byte PZWPLAN1 commitment from directory
   identities, basename, independently read journal and both held
   metadata records. Compare each held record with its named record.
3. Independently validate complete PZWSES01 framing, receipt, CSV,
   recomputed PZWRPL01 proof against independent journal. Recheck
   held/named metadata, directory identity and exact journal; compare
   fresh commitment SHA-256 against supplied token. No sync before this.
4. fsync held journal, FD5, held bundle, FD4 in order. After **each**
   successful sync, recheck both directory identities, exact independent
   journal bytes and both held/named metadata against initial commitment.
   Any failure stops the remaining sequence as uncertain.
5. Rewind held bundle, reread exact bytes into separate bounded buffer,
   compare every byte, repeat checks and exit 0. No target writes or
   namespace changes; reads may update filesystem atime.

| Exit | Meaning |
|---:|---|
| 0 | Exact guarded sync and final checks completed |
| 1 | Usage, malformed token/name or invalid directory authority |
| 3 | Early I/O or lease admission failure |
| 8 | Sync/post-admission sequence uncertain; preserve all evidence |
| 9 | Invalid/missing/mismatched evidence or initial pin/check failure |
| 12 | Cooperative lease busy; no sync |
| 13 | Stale/nonmatching well-formed token or final pre-sync observation mismatch |

A token is not authorization: caller must independently choose trusted
explicit directories; token is unkeyed, not secret, and not single-use.
No auto retry, cleanup or missing-bundle reconstruction. Keep all
evidence on failure and obtain a new plan if state changed. Token
does not bind directory pathname, so rename retaining inode is allowed.
No claim against malicious same-UID writers or namespace/device reuse.
Advisory cooperation excludes only participants using matching flock;
an uncooperative mutation can happen between the last check and a sync
or after final checks. Sync targets remain held descriptors, not
reopened names. Fsync success is not physical power-loss certification.
