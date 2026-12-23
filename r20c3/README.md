# R20-C3 — paired AVX2 masks and optional high-throughput reader

[Report](../research/R20-C3.md) · [Raw measurements](run/samples.csv) · [Kernel timings](run/kernel.csv)

The direct-byte stats and audit executables choose a 64-byte AVX2/POPCNT
callback once per stream; processors without AVX2 or OS-managed YMM state
use the existing C2 / C1 callback. No AVX-512 dependency. The 32-byte tail
uses a duplicated 16-byte shuffle table, and smaller tails use original C2.
CPUID checks maximum basic leaf, POPCNT, AVX, OSXSAVE, XCR0 XMM/YMM and AVX2.
VZEROUPPER is executed before entering the legacy-SSE fallback.

The existing v1 reader and stats ABI are unchanged. New .qP is a selector
with the same no-argument/returned-address ABI as .wP. New .hR has the same
arguments and status as .sR but reserves 64 KiB of stack and passes positive
chunks of up to 65,536 bytes. Only consumers accepting that span length may
opt in; original .sR remains available and capped at 16 KiB. Caller must
supply sufficient stack. Stats and CRC accept either length. No state layout
or output change.

```sh
printf 'a b\nc\n' | ./r20c3/stats
printf '123456789' | ./r20c3/audit
bash r20c3/verify.sh
python3 r20c3/bench.py r20c3/local-run
python3 r20c3/bench.py r20c3/local-run summary
python3 r20c3/kernel.py r20c3/local-run
```

Attempts retained: attempt1 (32-byte comparisons), attempt2 (32-byte
shuffle lookup), attempt3 (paired 64-byte masks with 16 KiB reader).
Attempt1 and 2 were measured together in attempt2/samples.csv; attempt3
was measured in attempt3/samples.csv. Historical benchmark scripts live in
attempt2 and attempt3; they accept a new output directory. Rebuild any
available archive using `bash r20c3/reproduce-attempt.sh attempt2 stats`.
The final selected kernel bytes are unchanged from attempt3, so its kernel
timings are retained in run/kernel.csv. Tests force software branches on
the current CPU, not physical validation on feature-limited hardware.

Only C comparison executables are compiled. The native executables are
produced from literal machine bytes using the existing resolver; objdump
only inspects the output.
