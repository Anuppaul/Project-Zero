# R22-R1 native authenticated cache writer

[Report](../research/R22-R1.md) · [Plan](PLAN.md) · [Checks](run/verify.txt)

Reproduce on Linux x86-64 with libsodium.so.23, glibc, openat2, trusted procfs and Python 3 with cryptography (external lab oracle only).

```sh
bash r22r/verify.sh
python3 r22r/bench.py
```

Native CLI: `cache SOCKET_FD CACHE_DIR_FD a|b q|a`. Same transport, framing, key pins, stdin ticket and signed response as [R22-Q](../r22q/README.md). Both FDs inherited and >=3. Open a separate cache directory (exact 0700 and owned by effective UID); use a dedicated cache directory per deployment. Lock the directory via independent open description before wire exchange (nonblocking). Authenticate entire reply and nested record. Status 0 only: create reserved cache.stage with exclusive create/0600, write exactly 6,567 bytes, fsync, close, re-open using confined loader, verify and byte-compare the private snapshot, atomically rename to cache.pkg, fsync directory, then output exact record. Stale stage removed only after successful reply. Cache may be rebuilt even if prior bytes are corrupt. Cache is derived state, not a trust anchor; raw signed record has no deployment ID, so local cache directory/deployment pairing is caller policy and consumers must authenticate fresh query independently. Cooperative private directory: no hostile same-UID writer between stage verification and rename.

| Exit | Meaning |
|---:|---|
| 0 | Signed success, exact cache record installed and directory sync returned success; stdout exact record |
| 1 | Malformed CLI |
| 2 | Authenticated empty; no cache mutation |
| 3 | Authenticated conflict; stdout verified current record; no cache mutation |
| 4 | Other failure; no success; authority or local rename may already have committed (e.g. output failure); query to recover |
| 5 | Local rename occurred, directory sync failed/uncertain; query to recover |

SIGALRM/SIGPIPE can terminate a process; query on a new connection to recover after any ambiguous failure. Five-second deadline after root setup for wire and cache work; blocked kernel I/O can delay termination. No automatic retry. Diagnostic cache-before stops after stage sync before revalidation; cache-after stops after rename before directory sync. Do not deploy diagnostic binaries.

R22-R2 will integrate live authority freshness checks into independent consumers. Until then this cache must not be interpreted as proof that its contents are currently authorized for execution. No remote service, production keys, confidentiality, ACL, physical power-cut or rollback-resistant authority storage proof.
