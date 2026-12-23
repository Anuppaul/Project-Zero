# R20-C2 · Native statistics optimization and stream audit

[Research report](../research/R20-C2.md) · [Protocol](PLAN.md) · [Raw results](run/samples.csv)

Linux x86-64, glibc 2.34+. Two direct-byte executables use the frozen R20-B
native resolver and R20 stream ABI. The original R20-C1 component is retained
as the portable default and fallback.

```sh
printf 'a b\nc\n' | ./r20c2/stats
printf '123456789' | ./r20c2/audit
# 9 0 1 cbf43926
./r20c2/audit < path/to/file
bash r20c2/verify.sh
```

Audit prints decimal byte count, LF count, ASCII-delimited word count, and
lowercase eight-digit IEEE CRC-32. It reads stdin once, accepts no arguments,
returns 1 for detected input or output error, and does not print a partial
result on an input error. The CRC is not a cryptographic integrity guarantee.

## ABI extension (optional; no change to v1)

`.wI` and `.wR` remain compatible with [R20 v1](../r20/ABI.md).
New `.wP` takes no arguments and returns in RAX the address of an ABI-compatible
consumer (SSE2+POPCNT when CPUID.01H:ECX[23] is set, otherwise the original
SSE2 C1 routine). The selected pointer is valid for the lifetime of that
loaded image and assumes the process can execute CPUID and that its allowed
CPUs expose the advertised feature consistently. No mutable global dispatch
state. Select once and pass the returned callback to the reader; never call
the internal `.pR` directly without the feature check.

The audit adapter owns an aligned state page: stats at offset 0 (25 bytes),
CRC at offset 32 (1028 bytes), selected callback pointer at offset 1064
(8 bytes). It forwards each borrowed span to both components, then prints
only after successful EOF. The callback uses its supplied context, not a
hard-coded address. The stats app needs no extra context fields.

Native instructions are literal bytes, not compiled or assembled. The
original C1 byte fragment is reused with entry-label aliases; the resolver
performs byte layout and relocations. The disassembly is for inspection.
The C compiler is used exclusively for baseline C.

```sh
bash r20c2/build.sh audit > /tmp/pz-audit
chmod +x /tmp/pz-audit
python3 r20c2/bench.py r20c2/local-run
python3 r20c2/bench.py r20c2/local-run summary
```

See [attempt 1](attempt1/) for the rejected per-chunk CPUID implementation.
The benchmarks are workload-specific virtual-host observations, not a claim
of universal speed or physical Ubuntu certification.
