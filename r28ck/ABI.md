# R28-CK bounded native recovery-state reporter

Linux x86-64 static literal executable dbes-recovery-state; two exact invocations: snapshot or reconcile owner-verified-quiescent. FD3 is readable non-O_PATH owner mode0700 directory; FD1 must be write-only pipe/FIFO, not regular file. No receipt input, arbitrary paths or native scripting runtime. FD1 output must be consumed only when complete and process exits 0. No stdout on admission, contention, lookup, sync or sample-disagreement refusal. Unexpected partial output/nonzero exit is not a report. FD2 unused.

Open independent directory OFD, exact owner/device/inode check, exclusive nonblocking flock compatible with marked CJ family. Sample seven fixed names with fstatat AT_SYMLINK_NOFOLLOW; absence only on ENOENT. For reconcile, successful fsync(FD3) between samples; snapshot performs no sync. Take second sample, verify directory identity, compare entire 624-byte records, and return one fixed record. No tracked files opened, written, removed, renamed or executed. External caller must independently verify quiescence before using reconcile; ack is not proof. Report is scoped to observed names and metadata under cooperative lock, not content integrity, process liveness, arbitrary directory inventory, permission to retry, or crash-proof durability. Directory fsync does not sync arbitrary file data. Same-UID uncooperative changes, namespace/filesystem substitution, power loss and malicious kernel remain outside qualified scope; two samples cannot rule out transient changes or mutation after output. Use only with compatible marked family; no automatic promotion or rollback.

## Record
Little endian 624 bytes: PZRECST1 (0–7), version u32=1 (8), record size u32=624 (12), action u32 (16: 0 snapshot,1 directory sync), classification u32 (20), present mask u32 (24), suspect mask u32 (28), directory device and inode u64 (32,40), effective UID u32 (48), entry count u32=7 (52), zero reserved (56–63).
Entries at offset 64+80*i, mask bit i:
0 .pz-guardian.intent
1 .pz-supervised.capture
2 .pz-receipt.stage
3 receipt.pzrsup
4 .pz-guardian.intent.quarantine
5 .pz-supervised.capture.quarantine
6 .pz-receipt.stage.quarantine

Each entry: u32 state (0 absent,1 metadata acceptable,2 suspect), u32 mode, u64 dev, inode, nlink, u32 uid,gid, u64 size, i64 mtime seconds/nanoseconds, i64 ctime seconds/nanoseconds. Absent entry all zeros. Acceptable = regular 0600, owner UID, single link; intent exactly 128 bytes, final 160–1048736 bytes, other names 0–1048736. No content format/digest validation; even acceptable marker can have invalid bytes. Class precedence 4 suspect metadata; 3 intent present; 2 capture or stage present (even alongside final); 1 final present, no other active tracked names; 0 no active tracked names (archives may remain). None of these is a certified clean/ready/committed result.

Exit codes: 0 complete stable observation (not acceptance); 1 bad args/descriptors; 40 busy; 41 lease/setup identity failure; 42 FD close setup error; 43 non-ENOENT lookup failure; 44 directory sync error; 45 sample disagreement; 46 incomplete report write. Default SIGPIPE behavior may terminate if output pipe reader closes. A failed/absent report is no evidence. Marked confirm independently validates the receipt and returns 8 for unknown original exit even after reconcile. Guardian exit56 never becomes a recovered original status.
