# R26-F — native resource and lifecycle components

Five reusable literal machine-byte components manage application memory,
descriptor lifetime and checked lifecycle transitions. Independent Text
Summary is a 1,956-byte native Linux x86-64 static executable which reports
UTF-8 bytes, Unicode scalar values and LF bytes.

```sh
printf 'hello\nবাংলা 😀\n' | ./r26f/fixtures/text-summary | od -An -tu8
# 27 bytes, 14 scalar values, 2 LF bytes
sh r26f/verify.sh
```

Verification requires Linux x86-64 with 4096-byte pages, Python 3, /proc
process visibility, seccomp errno filters for isolated test fault injection,
and the frozen native selector/Core and prior catalog. External tests use
ctypes, independent Python UTF-8 decoding and actual operating-system
resource probes. No Python or shared library in application runtime.
[ABI](ABI.md) · [Plan](PLAN.md) · [Research report](../research/R26-F.md).
