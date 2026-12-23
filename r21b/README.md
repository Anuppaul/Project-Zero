# R21-B · Crash-consistent native binary storage

[Contract](ABI.md) · [Research](../research/R21-B.md) · [Raw benchmark](run/samples.csv)

Four direct binary apps share R21-A framing and a native publication ABI.
Use a caller-created **dedicated** directory; reserve current.pzrf and
.pz-pending. Never act on an arbitrary directory containing unrelated
files with those names.

```sh
mkdir /tmp/pz-store-example
printf 'hello Project Zero\n' | ./r21b/commit /tmp/pz-store-example
./r21b/check /tmp/pz-store-example
./r21b/get /tmp/pz-store-example
./r21b/recover /tmp/pz-store-example
bash r21b/verify.sh
```

Commit atomically replaces one object, syncs the file and then directory.
Check validates without output. Get outputs validated frames, not an
atomic external output file. Recover discards pending and validates current.
Status 2 means an uncertain publication outcome, not safe to blindly retry.
Status 4 means no committed object. See ABI.md for full assumptions and
limitations, including no physical power-loss test.

```sh
bash r21b/build.sh commit > /tmp/pz-commit
chmod +x /tmp/pz-commit
python3 r21b/bench.py r21b/local-run
python3 r21b/bench.py r21b/local-run summary
```

Native machine bytes use the frozen R20-B resolver; only the conventional
C comparison is compiled. Test-only byte checkpoints are built separately
and killed by the external test harness; no hooks are present in published
production binaries. Host ptrace was denied, so syscall failure simulation
substitutes call results in test variants, not actual kernel faults.
[Attempt 1](attempt1/) preserves the earlier rename-error handling and
measurements; final behavior treats an attempted rename failure conservatively.
