# R22-R2 — independent authenticated native consumers

[Report](../research/R22-R2.md) · [Frozen plan](PLAN.md) · [Verification](run/verify.txt)

Linux x86-64 native exchange and ping now require a fresh nonce-bound, deployment-bound authenticated R22-Q response on an inherited connected stream separate from application traffic.

```sh
bash r22r2/verify.sh
python3 r22r2/bench.py
```

The Python harness provisions public test keys and independent authority workers, executes the actual binaries, and checks results using independent wire/receipt oracles. No compiler/assembler.

## CLI

- `exchange SOCKET_FD CACHE_FD a|b [a|b|f]`: exact existing R22-P framed stdin (little-endian u64 length, payload <=1 MiB, EOF). Stdout existing receipt (u64 length, u64 FNV-1a, payload). Mode defaults to a.
- `ping SOCKET_FD CACHE_FD a|b DATA_FD`: send PZ-PING-1 over the supplied connected DATA_FD using prior P framing. Stdout u32 minor + u64 FNV-1a. Authority and data FDs must not alias (numeric or same socket inode).
- Both: exit 0 success, 1 malformed application input/CLI, 2 application runtime failure, 3 authentication/cache rejection. SIGALRM/SIGPIPE can terminate on timeout/disconnect; nonzero is not success. Query and private cache loading have five-second startup deadline; timer canceled after successful activation, existing application deadlines unchanged. No fallback or automatic retry. Each launch uses one fresh authority connection.

Cache root must be inherited private directory (0700, euid). Use dedicated cache directory per deployment. Cache file cache.pkg must satisfy existing confined loader policy (exact signed record length, mode, link count, owner, openat2 constraints). Authority socket closes after reply; pinned server signature, deployment, nonce, status zero and nested record checked independently. Load private cache snapshot read-only, compare all 6,567 bytes, then set RX and resolve existing five exports (three for ping). A cache file replacement after successful activation cannot change the private snapshot. Authenticated query is an observation, not a lock or lease on current state: authority can advance immediately afterward. Existing active snapshots cannot be revoked. Wrong deployment response rejected; valid same-record replies from configured deployment can match raw cache (the record itself is not deployment-bound). No remote service, production keys, confidentiality, ACL, physical durability or hostile authority restoration resistance. Real deployment policy still open.
