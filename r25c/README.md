# R25-C — native strict binary inspector
[ABI](ABI.md) · [Frozen plan](PLAN.md) · [Research](../research/R25-C.md)

pz-inspect is a 1,784-byte static native Linux x86-64 executable: inspect canonical PZLAY01/PZLAY02 ELF, exact headers, file/memory boundaries, segment permissions, NX stack, entry, padding, plus explicitly supplied relocation evidence. It never executes an input binary, saves a file, or selects instructions. Native binary report provides precise failure category and segment/evidence index where applicable. Optional external report.py formats it as JSON.

## Try
From repository root:

    ./r25c/pz-inspect < r25b/fixtures/all-segments.elf > /tmp/pz-inspection.bin
    python3 r25c/report.py < /tmp/pz-inspection.bin
    ./r25c/pz-inspect < r25c/fixtures/r25b-all-segments.pzi > /tmp/pz-relocations.bin
    python3 r25c/report.py < /tmp/pz-relocations.bin

Use fresh private output paths; shell redirection is not exclusive. The first verifies structure only (zero evidence), the second also verifies three explicit relocation values. The formatter propagates native diagnostic status when reading a complete error report. Input is never run. The retained permission-fault fixture ELFs are structurally valid; this inspector intentionally accepts them, proving that structural correctness does not establish safe behavior.

## Scope
The profile is intentionally strict and bounded for DBES-generated files only. It does not parse arbitrary ELF, disassemble instructions, determine if code is safe, infer missing relocations or recover original component boundaries. The sidecar checks supplied offsets/values against mapped segment ranges; its completeness, provenance and authenticity require trusted upstream evidence. No runtime imports, signatures or cryptographic digest in this tool; R25-D adds digest-bound maintenance. Output can be incomplete on device failure, and blocking input requires external timeout.

## Verify
Run ./r25c/verify.sh on Linux x86-64 with Python, GCC for C comparison only, namespace/chroot support. Native binary itself requires no shared libraries or Python. Rebuild exact bytes, independent reference/C differential tests, actual isolated inspector and compare retained output. No input ELF execution. Benchmark: python3 r25c/bench.py.
