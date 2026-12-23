# R17 · Real desktop workload scaling

[Study](../research/R17.md) · [Summary](run/summary.csv) · [Raw Apps samples](run/samples.csv) · [Interaction samples](run/interaction.csv)

R17 benchmarks the existing Resources releases. It keeps the application files byte-identical. R16 remains the current experimental application. The new executable workload and clock reader are literal Linux x86-64 machine code. Shell and Python drive the experiment and produce tables. No application compiler or assembler is required.

![Apps workload comparison](run/scaling.svg)

## Run the application

On a trusted Linux x86-64 desktop with GTK 3, SQLite 3 and glibc 2.34 or newer, start the existing monitor from the repository root.

```sh
sha256sum -c r17/run/baseline.sha256
./r16/resources
```

## Reproduce the desktop experiment

Use a dedicated desktop test session with X11 or XWayland, Python 3, xdotool and sufficient free process slots for the test population. The observer changes window focus and sends keyboard input. Leave that session free of other interaction. The wrapper isolates application data but uses the current display. On Wayland, XWayland timing and a native Wayland client may differ. The test assumes an unscaled GTK layout and sufficient screen space for a 1100 by 800 window. Its pointer coordinates follow the existing R16 layout. If the window manager denies focus or changes the requested size, inspect those conditions before interpreting results.

```sh
bash r17/verify.sh
SECONDS_PER_VIEW=15 ROUNDS=3 bash r17/desktop.sh local-15s
```

The default wrapper runs three rounds of 30 seconds per Apps window. A fresh output folder is required for a new run. To capture separate display-server or compositor costs, supply the actual PIDs of the running display server and compositor as DISPLAY_PID and COMPOSITOR_PID in the environment, where accessible. Do not supply the same process twice. Missing counters remain blank. Whole-service CPU can include unrelated desktop activity. The published lab series captured the Xvfb PID and had no compositor.

For custom Apps-only populations, with a private test desktop already active, run the following commands from the repository root.

```sh
python3 r17/scale.py --levels 40 128 256 --rounds 3 --seconds 15 --out local-scale
python3 r17/report.py local-scale
```

The external driver maintains exactly the requested number of live worker children in 32 process-name groups, checks worker liveness and cleans up each cohort. The raw visible PID count includes the test infrastructure and any other visible processes. Population order and program order rotate through three rounds. Interactions and the separate event trace follow the Apps comparison. The wrapper uses fresh XDG data, configuration and cache folders. Snapshots are disposable, and exported rows are checked for a successful write.

## Direct binary components

| Artifact | Bytes | Interface |
|---|---:|---|
| [worker](worker) · [literal image](worker.hex) | 129 | Linux pause syscall loop. No input, output, polling or dynamic dependencies. Terminated by the observer. |
| [clock](clock) · [literal image](clock.hex) | 311 | Four-byte little-endian positive PID on standard input. Emits two consecutive 64-bit timespec pairs, target process CPU followed by monotonic wall time. |

Each single-segment ELF begins at virtual address 0x400000 with its entry at file offset 0x78. The file contains its own ELF header and program header plus explicit x86-64 instructions. The clock reader bounds-checks the PID, requests the target process CPU clock from the kernel, and fails on short input, failed clock reads or a short write. Both tools are independent of Project Zero shared runtime code. Decode their hex as bytes and compare them without linking. Never launch the worker manually unless you intend to terminate it.

```sh
python3 - <<'PY'
from pathlib import Path
for name in ('clock','worker'):
    path = Path('r17') / name
    assert path.read_bytes() == bytes.fromhex(path.with_suffix('.hex').read_text())
PY
```

## Evidence and interpretation

- [scale.py](scale.py) measures uninstrumented Apps CPU with process user and kernel ticks, samples RSS/PSS each second, and times launch to first visible window detection. It stores endpoint RSS/PSS and the highest sampled RSS. This is not an exact kernel high-water mark.
- [interaction.py](interaction.py) measures the production R16 process during the Processes view, churn, typing and secondary pages. [native.py](native.py) transports binary records for the clock reader. User and kernel ticks are retained alongside the native clock readings.
- A separate R16 test image emits the same native event trace used in earlier experiments to check sample timing, paused filtering, resume and raw row counts. It is excluded from CPU comparisons.
- [verify.sh](verify.sh) checks original build identity, native fixtures, both new ELF images and reproducibility of the Apps data summaries.
- [report.py](report.py) derives medians, threshold counts, paired differences and a static SVG. CPU is percent of one logical processor. Positive R16-minus-baseline differences indicate higher CPU use.
- The application launch window excludes the time spent setting up the fixture cohort. The program still performs its own startup, loading and sampling. The start measurement includes X11 detection latency.
- Hardware sensors depend on the running OS. The recorded trials used Debian and Xvfb without GPU or battery telemetry. Ubuntu 26.04 desktop validation remains open.

## Data integrity

Run `python3 r17/check_results.py` from the repository root to validate the published rounds, timestamps and row counts. The optional `--screens` flag on interaction.py requires ImageMagick and captures process data. It was disabled in this study.
