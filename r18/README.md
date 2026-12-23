# R18 · Native search scheduling

[Experiment](../research/R18.md) · [Protocol](PLAN.md) · [Raw observations](run/paired.csv) · [Results](run/summary.txt)

Run `./r18/resources` from the repository root on Linux x86-64 with the R16 system dependencies (GTK 3, SQLite 3, glibc). The application is a separate experimental executable. R16 remains available for comparison.

## Verify the bytes and the recorded measurements

```sh
sha256sum -c r18/SHA256SUMS
bash r18/build.sh | cmp - r18/resources
bash r17/verify.sh
python3 r18/check.py r18/run | diff -u r18/run/summary.txt -
```

The single changed instruction block is .EQ in [events.z](events.z). The x86-64 immediate BF6E000000 sets the first integer argument to 110. BE@.ED and 31D2 set the callback and null data. The existing .gt import schedules g_timeout_add. Pending edits share the same source ID at S+0x2c. The .ED handler resets it before running the same two GTK refilters and returning false. No edit extends the current timer. The independent one-second .ET sampler and all matching, model and UI fragments are unchanged. Bash orders the literal byte fragments for the existing R11 native resolver. No compiler or assembler emits application instructions.

## Repeat the experiment

Use a disposable, private X11 session with focus available, an unscaled 1100 × 800 window, xdotool, Python 3, procfs and room for 268 extra worker processes plus the test programs. The driver takes keyboard focus, and the exact row assertions assume a clean session with no unrelated matching processes. Never run during ordinary desktop interaction. From the repository root use a fresh output directory.

```sh
bash r18/desktop.sh r18/local
```

The recorded lab used separate fresh Xvfb sessions for paired and trace modes. For that setup run the two bench.py commands in desktop.sh on separate displays with isolated data directories. The wrapper uses one display for convenience. Do not use Python -O, which disables assertions.

The Python driver and checker are external. The probe modes insert calls to literal byte fragments from R14 and [key.z](key.z). Each trace row holds event ID (1 sample, 2 both refilters complete, 3 pause, 4 resume, 5 entry changed), GLib monotonic microseconds, raw and visible process counts. Probe CPU is excluded from production comparisons. Timing ends before paint. The controlled process fixture uses R17's native worker and clock. No process names from the host are logged.
