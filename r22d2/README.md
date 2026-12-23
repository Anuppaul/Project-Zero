# R22-D2 · Standalone native network SDK bootstrap
[ABI](ABI.md) · [Plan](PLAN.md) · [Report](../research/R22-D2.md)

Direct-byte resolver and bootstrap with two independent static ELF consumers. Required-bound and automatic modes resolve the versioned kernel vDSO from the initial auxiliary vector. The SDK is copied into an anonymous writable page, bound, then sealed RX before any SDK call. Forced fallback and automatic unsupported-layout fallback retain the direct syscall clock.

```sh
bash r22d2/verify.sh
python3 r22d2/bench.py /tmp/r22d2-samples.csv
```

Python is byte packing/rel32 and ELF layout, external test/oracle and measurements only. Native executables do not need Python, host dynamic linker or user-space shared libraries. Fixtures expect an inherited Unix stream fd (3..9) from a trusted broker; not a public standalone network service. Inspect full test and process-pair results under run/. Startup results are not equivalent to R22-D1 direct-call timings.
