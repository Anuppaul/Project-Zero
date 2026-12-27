# R28-AM native unified inventory ABI

`inventory-report.elf` takes no arguments. FD4 and FD5 explicit distinct
readable bundle/journal directory authorities with R28-AL owner/mode checks;
FD1 writable pipe/FIFO only. No display, stdin or stderr required.
Unrelated descriptors closed, borrowed directory positions unchanged.
No external executable path lookup: the exact reviewed R28-AL native
inventory-names and inventory-classify executables are embedded, copied into
separate sealed memfds with verified seal mask, forked and execveat-launched
sequentially. The parent reads bounded private pipes, requires complete
expected output and exact owned-child status zero before use. Child sets
SIGKILL on parent death and checks parent PID; synchronous reads/waits
have no hard time bound. No file creation, deletion or sync of targets;
anonymous memfds/pipes only, target read atime may change.

## Observation protocol

1. Scan canonical sorted union, max 256 names, 64 ASCII bytes each.
2. For each name, compare descriptor-relative nofollow metadata snapshots
   before/after exact standalone classifier; store its 34-byte canonical
   result and both snapshot records. An indeterminate child code prevents
   success.
3. Rescan and compare exact name list; repeat complete classification and
   before/after snapshots, compare against baseline.
4. Third name scan, final per-entry metadata-only sweep against baseline,
   fourth identical name scan and directory identity/authority check.
5. Emit one staged canonical JSON report, e.g.
   `{"snapshot":"observed-stable","entries":[{"name":"a","journal":1,"bundle":1,"pair":1}]}`
   plus LF. Empty entries allowed. R28-AL enum codes 0..2 as applicable;
   no code-3 entry in successful report. A matched pair is not proof of
   durability or authenticity.

Metadata record per side (80 bytes): presence marker, device, inode, nlink,
mode, uid, gid, size, mtime seconds/nanoseconds, ctime seconds/nanoseconds;
absent all zero only on ENOENT. Atime excluded to avoid falsely flagging
reads. Exact comparison, not a lock or generation counter. The report can
miss transient modifications reverted between observations and changes after
final observations, including metadata-preserving untrusted storage.
No atomic or globally consistent snapshot claim.

Exit 0 complete observed-stable report, 1 arguments/authority, 2 initial
inventory cap, 3 I/O, child or output failure, 8 detected uncertainty
(including later inventory failure or indeterminate child state), 9 initial
unsupported inventory name. No report before successful full observation;
output pipe failure can leave an incomplete prefix (discard on nonzero).
Caller must drain output. No automatic recovery/cleanup.
