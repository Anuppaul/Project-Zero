# R28-X — native Inventory Snapshot Summary and direct application workflow

[Research](../research/R28-X.md) · [ABI](ABI.md) · [Plan](PLAN.md) · [Dependencies](DEPENDENCIES.md) · [Gate audit](gate-audit.json)

Inventory Snapshot Summary is a 1,693-byte static Linux x86-64 application directly authored from literal machine bytes with the existing pinned SDK read/write components. It accepts only the fixed 21-byte Inventory Tally v7 snapshot records, checks the entire stream before emitting a JSON report, and calculates first/last/min/max per column. Snapshots are not inventory transactions, so it intentionally does not sum rows or infer resets.

```sh
printf '000001,000010,000003\n000020,000002,999999\n' | ./r28x/fixtures/inventory-summary.elf
```

```json
{"rows":2,"first":[1,10,3],"last":[20,2,999999],"min":[1,2,3],"max":[20,10,999999]}
```

Actual private Xorg GUI workflow: an OS pipe directly connects the unchanged v7 stdout to the new native summary or frozen generic CSV Profile. No Python parsing, forwarding, tee or rewriting in the live pipe. Python and Xlib/XTest are external test-control/oracle tools only. Check **both** producer and consumer exit codes; a valid consumer report after GUI cancellation/disconnect is not a successful workflow. The caller controls process lifecycle and deadlines; the summary itself is a bounded-input, blocking stream consumer. No durability, receipt, arbitrary real-time or production claims.

Run `./r28x/verify.sh` in an authorized Linux x86-64 lab. `--new-only` skips the separate full R28-W replay. `--require-production` deliberately exits 3: production acceptance remains NOT_ACCEPTED. For retained lab reports:

```sh
python3 -B r28x/test.py ./.r28x-owner-work ./.r28x-owner-evidence
python3 -B r28x/test_audit.py ./.r28x-owner-evidence
```

Use fresh caller-owned directories and a disposable private Xorg server. The actual local Unix-display path is still an independent R28-U gate; use `./r28w/verify.sh --require-local` on a capable authorized host. Files `expected-snapshots.csv` and consumer JSON reports distinguish the independently expected input sequence from actual native outputs.
