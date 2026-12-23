# R22-N — persistent signed active package

[Report](../research/R22-N.md) · [Frozen plan](PLAN.md) · [Verification](run/verify.txt)

Linux x86-64 with glibc, libsodium.so.23, openat2 and trusted procfs. Public reproducible test key only. Both native consumers use an inherited private directory FD, not an arbitrary package pathname.

```sh
bash r22n/verify.sh
python3 r22n/bench.py
d=$(mktemp -d)
cat r22l/v0.manifest r22h/network-sdk.bin >"$d/old"
cat r22l/v1.manifest r22j/network-sdk-v1.1.bin >"$d/new"
chmod 600 "$d/old" "$d/new"
exec 9<"$d"
r22n/lifecycle 9 i old
printf '\\003\\000\\000\\000\\000\\000\\000\\000abc' | r22n/exchange 9 a | od -An -tx1
r22n/lifecycle 9 u new
r22n/lifecycle 9 r old
exec 9<&-
rm -r -- "$d"
```

The manager keeps the entire signed 6,479-byte envelope (80-byte manifest, 64-byte Ed25519 signature, 6,335-byte payload) in both stage.pkg and active.pkg. It validates candidate, current (update/rollback) and stage against R22-L keys and pins. The stage and candidate are compared in full before atomic rename. R22-M exit codes, lock, reserved names and transition policy remain unchanged. A raw legacy active file is intentionally rejected; use a fresh private root for this experiment. No destructive auto-migration.

exchange ROOTFD [a|b|f] and ping ROOTFD CONNECTED_FD retain R22-J wire and output formats. Both independently open the fixed active.pkg through the R22-M confined descriptor policy, authenticate a bounded private snapshot, seal it RX, then resolve package exports from its payload interior. No package call before authentication. Each process owns its snapshot; no live hot-patching. Consumers assume trusted inherited directory FD, dynamic loader and libraries. Invalid root/active exits 3, before network work. Diagnostic exchange-snapshot pauses after authentication and before export lookup; manager diagnostics are as in R22-M, with lifecycle-open probing only the candidate. Do not run diagnostics as normal programs.

No production key, key rotation, persistent monotonic anti-replay state, hostile same-UID directory writer protection, or physical durability guarantee. Whole valid signed release substitution may still replay an approved older release. Explicit rollback remains supported.
