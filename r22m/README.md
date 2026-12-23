# R22-M signed package activation experiment

Public reproducible test key only. Linux x86-64 with glibc and installed libsodium.so.23. See [report](../research/R22-M.md) and [frozen plan](PLAN.md).

```sh
bash r22m/verify.sh
python3 r22m/bench.py
d=$(mktemp -d)
cat r22l/v0.manifest r22h/network-sdk.bin >"$d/old.signed"
cat r22l/v1.manifest r22j/network-sdk-v1.1.bin >"$d/new.signed"
chmod 600 "$d/"*.signed
exec 9<"$d"
r22m/lifecycle 9 i old.signed
r22m/lifecycle 9 u new.signed
r22m/lifecycle 9 r old.signed
exec 9<&-
rm -r -- "$d"
```

CLI contract follows R22-K (inherited private root directory descriptor, bounded single component, operation i/u/r), but source is exactly one 6479-byte R22-L signed envelope. A raw pinned package is insufficient for every operation. Active and stage remain raw 6335-byte packages for legacy consumers. The manager requires a 0700 euid-owned root and private 0400/0600 single-link regular source. Trusted procfs and openat2 are required. The signed loader verifies an anonymous private snapshot, seals it read-only, and returns its payload interior to the manager. No reopening the source by name. Stage receives exactly those payload bytes, is synced, closed, checked with the R22-K pinned loader and compared bytewise with the authenticated snapshot before atomic rename. Stage filename remains subject to cooperative-directory assumptions.

Exit codes as R22-K: 0 success, 1 malformed CLI, 2 precommit I/O/lock/init or stage verification, 3 policy or signature reject, 4 commit with directory sync failure. Dynamic loader failures can use different codes; accept only 0. No package code is invoked. Test-only executables stop at the following checkpoints.

| Diagnostic variant | Stop point |
|---|---|
| lifecycle-open | Source O_PATH trusted stat, before readable procfd reopen |
| lifecycle-verified | Signature approved and read-only snapshot sealed, before staging |
| lifecycle-before | Stage written and synced, before revalidation |
| lifecycle-after | Rename completed, before directory fsync |

No production trust, persistent signed provenance in active file, anti-replay state, key rotation, hostile same-UID directory writer resistance or physical power-loss guarantee. Legacy unsigned manager remains available as a distinct frozen artifact. The trusted loader and libraries are part of the security boundary.
