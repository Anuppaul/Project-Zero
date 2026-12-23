# R16 · Native UI invalidation optimization

[Research report](../research/R16.md) · [Measured CPU](run/summary.csv) · [Native call counts](run/counter-summary.csv)

R16 preserves the R14 Resources interface and telemetry. The change is to when UI work is requested, not the sampling interval or the measurements displayed. GTK 3, glibc and SQLite remain system dependencies. The existing R11 native byte resolver places instructions and relocation references; there is no source-language compiler or assembler in the application build.

## What changed

| Direct-byte path | Optimization | Correctness constraint |
|---|---|---|
| .iA / .iB | Compare label text with the actual GTK label text before calling the setter | Preserve exact text; free the owned string exactly once |
| .iU / .XT | Format the continuously changing Processor status only when visible; refresh it immediately on Processor selection | The sample number and uptime still advance on every live tick; selecting Processor while paused displays the frozen sample |
| .XC | Four-slot cache of last numeric value by actual renderer pointer; format into stack buffer with snprintf | Each renderer only skips an exactly repeated value. A full table falls back to setters, and formatting remains identical |
| .iG / .EG | Compare graph ID, visible history length and all 60 values before explicitly queueing a draw | Redraw while initial graph grows, after a changed sample or history, on plot switch and after toggling logical CPUs. GTK still handles expose/resize/theme drawing |
| .PG | Calculate the scale once for the disk/network graph instead of once per point | Same history, denominator and plotted values |
| .ET | Invoke the same TK callback directly from the existing 1,000 ms GLib timer | Search remains separately coalesced; pause removes the timer; resume samples immediately |

The clock, process scan, telemetry readers, system histories, search/filter, GTK XML, lazy pages, model update logic and SQLite store are reused unchanged. There are no hidden changes to the refresh interval, process coverage, layout or data collection frequency.

### Native cache layout

The existing state page S reserves offsets 0x600–0x63f for four renderer identities and their cached signed 32-bit values (16 bytes per slot). Offsets 0x700–0x7ff hold the most recently requested graph tag plus one, visible sample count and 240 bytes of history. Initial zero contents mark a cold cache. A tab switch or logical-core toggle clears the graph tag. Cache keys are exact, not hashes. The renderer identities live for the lifetime of the corresponding single-built GTK pages; a fifth identity cannot overwrite any of the four slots. These caches do not store private text, paths or process names.

The native counter probe is a **separate test-only build**. It uses S+0x900–0x95f for twelve little-endian 64-bit values, records ten cumulative counters plus the sample number and page, and writes a 96-byte record at tick exit. The probe does not modify production binaries or estimate their CPU.

## Build and verify

From the repository root:

```sh
sha256sum -c r16/SHA256SUMS
bash r16/build.sh | cmp - r16/resources
python3 r16/build_probe.py r16 --mode plain | cmp - r16/resources
bash r16/test-label.sh
bash r16/test-cell.sh
bash r16/test-graph.sh
```

The native fixtures reuse the exact optimized routines, replacing only GTK endpoints with native test stubs. The fixtures test empty/unchanged/changed labels, byte-exact numeric formatting, cache hits and misses, full renderer table fallback, partial graph growth, steady saturation, history changes, graph switching and explicit invalidation. Python performs external observation and exact string insertion of probe call references; the literal instruction bytes are authored directly.

To run the production application on Linux x86-64 with GTK 3, glibc 2.34+ and SQLite 3:

```sh
./r16/resources
```

Use a disposable account and private X11 display. Benchmark and GUI scripts need Python 3, xdotool, Xvfb, xauth and ImageMagick for screenshots. Set a fresh HOME, XDG_RUNTIME_DIR and XDG_DATA_HOME; set LC_ALL=C.UTF-8 GSETTINGS_BACKEND=memory G_DEBUG=fatal-warnings NO_AT_BRIDGE=1 GDK_BACKEND=x11. Snapshot/export writes to the isolated XDG data directory. The GUI script replaces local evidence captures and may show process names.

```sh
xvfb-run -a -s '-screen 0 1400x1050x24' python3 r16/benchmark.py --pairs 3 --seconds 12 --sleepers 40 --out local-r16
python3 r16/summarize.py local-r16
xvfb-run -a -s '-screen 0 1400x1050x24' python3 r16/count_trace.py --sleepers 40 --intervals 6 > local-r16/counters.csv
python3 r16/summarize.py local-r16 --counters local-r16/counters.csv
xvfb-run -a -s '-screen 0 1400x1050x24' bash r16/trace-events.sh
xvfb-run -a -s '-screen 0 1400x1050x24' python3 r16/churn.py
xvfb-run -a -s '-screen 0 1400x1050x24' bash r16/desktop.sh
```

The published measurements ran on Debian/Xvfb over loopback, not a physical Ubuntu desktop. Each trial uses the same 40 sleeping fixture processes in eight name cohorts. The script rotates launch order among R13/R14/R16, waits three seconds before measurement on each page, and records uninstrumented process CPU (one logical CPU), visible-window latency, RSS/PSS and optional separate X server CPU. See [environment](run/environment.txt). The fixed sleeper workload does not simulate full desktop activity; the short churn test is a correctness check rather than a sustained performance study.
