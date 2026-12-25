# Native instruction-aware lossless representation (R25-F)
One static Linux x86-64 executable pz-repr supports exact byte encoding and decoding. See [ABI](ABI.md), [frozen dictionary](dictionary.json), [report](../research/R25-F.md). Exact forms represent byte sequences common in x86-64 instructions; literal fallback supports every byte. No instruction boundary/semantic inference, no app lookup, compilation or execution.

From repository root:
```sh
r25f/pz-repr e < r25e/fixtures/workflow.pzf > /tmp/workflow.pzir
r25f/pz-repr d < /tmp/workflow.pzir > /tmp/workflow.pzf
cmp /tmp/workflow.pzf r25e/fixtures/workflow.pzf
```

For a native workflow, invoke pz-flow in its trusted private work directory using the decoded request. The retained test verifies actual native pipe and isolated execution of reviewed output only. Check exit codes before publishing; trusted input external digest and separate execution authorization required. Encoding can expand some data; the 48-byte header includes SHA-256, not authentication. Input and restored bytes capped at 1 MiB.

Rebuild with python3 r25f/repr_layout.py /tmp/pz-repr (external explicit packing/fixups); reproducibility and acceptance with sh r25f/verify.sh. Python is not a native runtime dependency. No new C comparison or time benchmark; representation byte sizes are functional evidence only.
