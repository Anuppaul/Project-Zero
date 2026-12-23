# R22-P — authoritative lab anchor and recoverable cache

[Report](../research/R22-P.md) · [Plan](PLAN.md) · [Verification](run/verify.txt) · [TPM probe](run/environment.txt)

Linux x86-64, glibc, libsodium.so.23, openat2 and trusted procfs. R22-O signed 6,567-byte record unchanged. No compiler or assembler generates native executable code. No actual TPM device/tools in this lab.

```sh
bash r22p/verify.sh
python3 r22p/bench.py
d=$(mktemp -d)
mkdir -m 700 "$d/anchor" "$d/cache"
python3 - "$d/cache" <<'PY'
from pathlib import Path
import sys
sys.path.insert(0,'r22o')
from vectors import ticket
d=Path(sys.argv[1])
for seq,old,new in ((1,0xffffffff,0),(2,0,1),(3,1,0)):
 p=d/str(seq);p.write_bytes(ticket(seq,old,new));p.chmod(0o600)
PY
exec 8<"$d/anchor" 9<"$d/cache"
r22p/lifecycle 8 9 i 1
r22p/lifecycle 8 9 u 2
r22p/lifecycle 8 9 r 3
cp "$d/cache/1" "$d/cache/active.pkg"
r22p/exchange 8 9 a </dev/null  # exit 3 (mismatch before input)
r22p/lifecycle 8 9 c -          # recover from unchanged anchor
printf '\\003\\000\\000\\000\\000\\000\\000\\000abc' | r22p/exchange 8 9 a | od -An -tx1
exec 8<&- 9<&-
rm -r -- "$d"
```

## Contract

- CLI: lifecycle ANCHOR_FD CACHE_FD i|u|r SOURCE_NAME; source filename resolves only in cache. Both private roots must be distinct device/inode identities; exact 0700 and effective UID ownership. The anchor directory descriptor and its integrity are trusted provisioning inputs.
- Anchor is the authoritative full authenticated record. Manager checks transition sequence against anchor, not cache. It locks the anchor's independent open description. Stage, fsync, validate exact bytes and rename in anchor; sync anchor directory before starting cache publication. Apply equivalent stage/rename/sync in cache. Each stage is in its target filesystem, so no cross-filesystem rename required.
- Return 0 for both commits (or recovery) completed, 1 invalid CLI, 2 local pre-anchor-commit failure or lock busy, 3 policy/integrity, 4 anchor committed but cache publication or anchor/cache directory sync incomplete. On 4 use recover, not replay. Any failed cache mirror can be retried without new ticket.
- lifecycle ANCHOR_FD CACHE_FD c - verifies authoritative record, syncs anchor dir and rebuilds cache; never increments or changes anchor.
- exchange ANCHOR_FD CACHE_FD [a|b|f] and ping ANCHOR_FD CACHE_FD CONNECTED_FD verify both exact signed snapshots and compare full bytes before resolving/executing package exports. Reject mismatch with exit 3 and no protocol output. Readers that acquired matching snapshots before a concurrent commit may finish with those private snapshots.
- Diagnostic binaries stop at anchor before rename, anchor after rename, anchor synced, cache before rename, cache after rename. exchange-snapshot stops after identical authenticated snapshots acquired. Do not use them for normal operation.

## Threat boundary

This proves restoring or replacing **only** the cache (including the entire directory) does not reset the anchor sequence. The lab anchor is an ordinary separate private directory, not a TPM or an independently secured service. A caller with authority to restore/reset both directories or choose another anchor FD can replay earlier signed states; this was reproduced. No same-UID malicious anchor writer, backup restore of anchor, cross-deployment ticket separation, production keys, or physical power-loss guarantee. The cache stage remains subject to cooperative publication; consumers fail closed if cache differs from the trusted anchor.
