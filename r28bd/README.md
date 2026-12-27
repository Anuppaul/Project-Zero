# R28-BD — Guarded native stored supervised resync

7,685-byte direct literal Linux x86-64 static candidate. Independently
admit stored PZRSSUP1 content, caller-supplied body digest and exact
publication device/inode under FD7. Two bounded exact reads before
sync, then fsync held file and fourth directory in order, each followed
by full metadata/authority checks and exact bounded reread.

33 candidate groups (23 native, four actual private Xorg, six installed
native author). Actual byte corruption/truncation, stale inode, rehash
attacks, sync/reread failure, both sync-stage byte/metadata/namespace
and directory authority changes, SIGKILL, retry and report delivery.
No target access, write or namespace mutation. [ABI](ABI.md).

Run ./r28bd/verify.sh in private lab; --new-only skips the frozen chain;
--require-external exits 3 after bounded verification.
