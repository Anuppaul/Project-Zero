# Rejected per-chunk CPUID experiment

This first working variant selected POPCNT on every callback, including each
16 KiB read. It passed the recorded tests but all four large stats workloads
regressed compared with C1. The exact binaries, byte fragments and measurements
are retained here. The final implementation moves dispatch outside the loop.
The original stats adapter is r20/app/stats.z and ABI fixture is r20c/abi.z.
The initial build concatenates stream/CRC as appropriate, stats.z, then the
app adapter, with dprintf import for CLI apps, and appends the C1 stats fragment
without its first line and with its .wR label renamed .wB. See build.sh.
