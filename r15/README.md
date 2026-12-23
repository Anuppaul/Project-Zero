# R15 · Native performance profiling

[Research report](../research/R15.md) · [Sparse-process results](run/summary.csv) · [Raw clock deltas](run/frames.csv) · [Uninstrumented controls](run/controls.csv)

R15 is an observation stage, not a replacement for the production Resources app. Both R13 and R14 remain unchanged. Test-only executables emit binary counters to stdout. On an ordinary desktop, continue to run `../r13/resources` or `../r14/resources` instead.

## Reproduce

Use a disposable Linux x86-64 account or private X11 test session with GTK 3, glibc 2.34+, SQLite 3, Python 3, Xvfb, xauth, xdotool and ImageMagick (only for screenshots). Do not launch the instrumented executables without consuming or redirecting stdout. Do not use a personal XDG data directory; the monitor can save snapshots and overwrite its CSV export. Profiling requires the kernel thread CPU clock but no ptrace, performance-counter permissions or compiler.

From the repository root:

```sh
sha256sum -c r15/SHA256SUMS
python3 r15/build.py r13 --plain | cmp - r13/resources
python3 r15/build.py r14 --plain | cmp - r14/resources
python3 r15/build.py r13 | cmp - r15/profile-r13
python3 r15/build.py r14 | cmp - r15/profile-r14
python3 r15/calibrate.py
```

From a private shell, point HOME, XDG_RUNTIME_DIR and XDG_DATA_HOME to empty temporary directories. Set `GSETTINGS_BACKEND=memory G_DEBUG=fatal-warnings LC_ALL=C.UTF-8 NO_AT_BRIDGE=1 GDK_BACKEND=x11`. Use the same environment for both revisions.

```sh
xvfb-run -a -s '-screen 0 1400x1050x24' python3 r15/profile.py --pairs 3 --intervals 6 --out local-r15
python3 r15/summarize.py local-r15
xvfb-run -a -s '-screen 0 1400x1050x24' python3 r15/validate.py --screenshots local-r15/screens
```

The historical experiment used a dedicated Xvfb display over loopback because local X11 sockets were unavailable in that container. Normal desktop reproduction may use a private Unix socket instead. The instrumented control series is exploratory; numerical equality with recorded timings is not expected. The observer supports a fixed nonbusy process fixture through `--sleepers N` (eight process-name cohorts). The separate pilot uses `--pairs 1 --intervals 5 --sleepers 40 --out local-r15-load`. All fixture processes are terminated after the run.

## Native implementation

The R11 byte resolver packages the existing literal instructions and these additional direct bytes. It resolves labels and addresses; there is no assembler, C, Rust or other source compiler creating the executable instructions. Python assembles the list of fragments, inserts byte-probe call references, drives X11 and reads CSVs. The GTK and SQLite libraries remain runtime dependencies.

```mermaid
flowchart LR
  A[R13 or R14 live callback] --> B[Native entry and exit markers]
  B --> C[Linux thread CPU clock]
  C --> D[State counters]
  D --> E[400-byte record]
  E --> F[External observer]
  F --> G[CSV and scope totals]
  H[Original unmodified ELF] --> I[proc stat user and kernel ticks]
  I --> F
```

- [clock.z](clock.z) issues Linux x86-64 syscall 228 with clock ID 3 (CLOCK_THREAD_CPUTIME_ID). The clock stack slots store seconds and nanoseconds, converted to a 64-bit nanosecond count. Entry/exit markers preserve flags and the caller's relevant general registers. The single GTK thread owns the counters. The state region starts at S + 0x400; this is distinct from the existing event state and cached labels.
- [markers.z](markers.z) defines sixteen explicit begin/end slot pairs; [build.py](build.py) checks the exact textual match count for every insertion to fail on incompatible source revisions. No original binary is overwritten.
- [calibration.z](calibration.z) exercises 10,000 empty marker pairs. [calibration.csv](calibration.csv) contains five independent runs of that loop.

### Record ABI

Each stdout record is exactly 400 bytes, 50 little-endian unsigned 64-bit integers.

| Word indices | Meaning |
|---|---|
| 0–15 | Most recent start timestamp, per slot |
| 16–31 | Accumulated inclusive CPU duration in ns, per slot |
| 32–47 | Number of completed scopes, per slot |
| 48 | Absolute thread CPU clock at record emission (ns) |
| 49 | Application sample number |

The probe writes one record at the end of each TK callback. It exits on unavailable clock or an incomplete write. This is intentionally a test-only transport. Do not interpret cumulative counter snapshots as independent observations: [profile.py](profile.py) differences adjacent records and validates progression and live cadence. Thread time includes GTK/library work and kernel CPU on the calling thread. The separate control measures whole-process CPU using user and system ticks. Neither includes Xvfb.

| Slot | Inclusive scope |
|---|---|
| A | Live tick (TK) |
| B | System sampling (SY) |
| C | Hardware sampling and accompanying label work (HW) |
| D | Disk/network sampling (IO; two calls per tick) |
| E | Process refresh (FS) |
| F | Per-process model update (RU; within E) |
| G | Per-app group model update (RG; within E and H) |
| H | Group aggregation and group rows (GD; within E) |
| I | Stale-row sweeping (Rj; within E) |
| J | Custom graph draw callback (PG) |
| K | Cell formatting callback (XC) |
| L | Logical-CPU data/text generation (CP) |
| M | Selected tick-level label, text, progress and queue-draw calls |
| N | Proc traversal (PS; within E) |
| O | Search/filter update (R14 dispatch only) |
| P | Coalesced dispatch (ED, R14 only; includes TK; completes after record emission) |

For additive reporting, subtract F + G + I from E, and subtract B + C + D + E + L + M from A. Thread clock delta minus A is the between-tick residual. Draw, cell, traversal, aggregation, filter and dispatch are reported as separately measured *inclusive* subscopes, not added a second time. A dispatch completion appears in a subsequent record. No instruction-level attribution or exclusive GTK cost is implied.

## Evidence

![Native scope chart](scopes.svg)

- [40-sleeper pilot](load/summary.csv), [raw live intervals](load/frames.csv), [control windows](load/controls.csv) and [environment](load/environment.txt).

- [Raw measurements](run/frames.csv), [control samples](run/controls.csv), [per-launch results](run/trials.csv), [derived summary](run/summary.csv)
- [Environment](run/environment.txt), [baseline identities](run/baseline.sha256), [verification](validation.txt)
- All process CPU values are in percent of one logical CPU, not percent of the nine available CPUs.
- This is a small container study, not Ubuntu 26.04 desktop or a claim about other machines. No isolated syscall tracing, screen compositor or representative physical sensors are available.
