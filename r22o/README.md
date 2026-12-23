# R22-O — signed transition replay protection

[Research](../research/R22-O.md) · [Plan](PLAN.md) · [Verification](run/verify.txt)

Linux x86-64, glibc, libsodium.so.23, openat2, trusted procfs. Python cryptography generates public reproducible **test-only** signatures externally. Neither production keys nor a protected monotonic hardware counter are provided.

```sh
bash r22o/verify.sh
python3 r22o/bench.py
d=$(mktemp -d)
python3 - "$d" <<'PY'
from pathlib import Path
import sys
sys.path.insert(0,'r22o')
from vectors import ticket
d=Path(sys.argv[1])
for seq,old,new in ((1,0xffffffff,0),(2,0,1),(3,1,0),(4,0,1)):
 p=d/str(seq);p.write_bytes(ticket(seq,old,new));p.chmod(0o600)
PY
exec 9<"$d"
r22o/lifecycle 9 i 1
r22o/lifecycle 9 u 2
r22o/lifecycle 9 r 3
r22o/lifecycle 9 u 2  # rejected: stale sequence (exit 3)
r22o/lifecycle 9 u 4  # fresh authorization
printf '\\003\\000\\000\\000\\000\\000\\000\\000abc' | r22o/exchange 9 a | od -An -tx1
exec 9<&-
rm -r -- "$d"
```

## Record ABI

Exactly 6,567 bytes: 24-byte transition message, 64-byte Ed25519 transition signature and 6,479-byte R22-L signed release envelope. Little-endian integers.

| Offset | Field |
|---:|---|
| 0 | ASCII PZTRN001 (domain) |
| 8 | u64 sequence, nonzero |
| 16 | u32 previous minor, 0xffffffff for initial absent state |
| 20 | u32 target minor |
| 24 | 64-byte transition signature over bytes 0–23 |
| 88 | R22-L envelope (fixed pinned release per target minor) |
| 232 | 6,335-byte native package |

The transition authority is independent of the R22-L release key, and target minor is bound to the approved release manifest. This is adequate for the frozen exact two-version catalog only; a general multi-release ABI must explicitly bind content digest and deployment identity. Initial ticket must have sequence 1, absent source and minor zero. Subsequent ticket must describe a valid 0→1 update or 1→0 rollback and be exactly current sequence+1, without wraparound. Explicit rollback **advances**, never decrements, the sequence. A reusable signed release is not a reusable transition. Current and stage records get the same two-level authentication; candidate and stage complete bytes compared before rename. Active record commits counter and payload together under R22-N cooperative root lock and atomic rename. Exit codes and FD/mode rules inherited from N. Legacy N envelope not auto-migrated.

Both consumers independently validate the entire committed record before resolving native exports, retaining R22-N CLI and output formats. They cannot independently establish freshness beyond the trusted active state.

Threat boundary: a caller may supply malicious, stale or out-of-order candidate files; the committed state directory and cooperative manager are trusted. Complete state restoration/deletion, cross-root replay, malicious same-UID directory editing, signing-authority compromise, physical power-loss durability and actual production key management are not solved. The test explicitly demonstrates full-state restoration re-enables replay. Do not treat a signed local counter as a hardware monotonic anchor.
