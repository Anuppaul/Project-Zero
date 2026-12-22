# Ubuntu Resources and Project Zero R11

22 December 2026 · Linux x86-64 · [Benchmark code](bench.py) · [Raw observations](run/samples.csv) · [Summary](run/summary.csv)

Same Debian 13 Xvfb session with Ubuntu 26.04 binaries and a mixed library environment. Ubuntu's sidebar remained empty. R11 showed more groups and used more CPU in all six pairs. Native Ubuntu desktop verification remains open.

| Apps view · six pairs | Ubuntu Resources 1.10.2-0ubuntu3.1 | R11 |
|---|---:|---:|
| Main executable (decimal MB) | 4.820480 | 0.067144 |
| Median PSS (MiB) | 81.46 | 32.33 |
| Median summed RSS (MiB) | 91.79 | 32.90 |
| Median CPU (% of one core) | 1.94% | 5.75% |
| Median launch to visible window | 1,691 ms | 1,088 ms |

R11 used 60.3% less median PSS. Its median window appearance time was 35.7% shorter, with a faster launch in four of six pairs. Its median CPU cost was 2.97× Ubuntu's. These ratios compare medians. The executable was 98.61% smaller for the main ELF alone.

| Observed range across six launches | Ubuntu | R11 |
|---|---:|---:|
| PSS (MiB) | 81.30–82.46 | 32.20–32.48 |
| Summed RSS (MiB) | 91.63–92.79 | 32.77–33.04 |
| CPU (one core) | 1.00–3.50% | 2.50–13.98% |
| Window visible (ms) | 822–2,320 | 348–2,718 |

## What was actually running

| Ubuntu Resources · Apps | Project Zero R11 · Apps |
|---|---|
| ![Ubuntu Apps with System Processes and an empty sidebar](run/ubuntu.png) | ![R11 Apps with live process groups and sidebar](run/r11.png) |

Both screenshots are from pair 0 after sampling. The Ubuntu build displayed System Processes with an empty sidebar. R11 displayed several process groups and a populated sidebar. This sandbox exposes /proc but lacks /sys, a GNOME session, physical sensor access and a normal desktop workload. Both opened the Apps page, but the rendered work differs. These results cannot isolate the effect of writing machine code directly. They do not establish performance on a native Ubuntu desktop.

### Measurement protocol

- One Debian 13.7 x86-64 sandbox, kernel 6.18.64, AMD EPYC 7763 as exposed to the guest, one Xvfb server at 1400×1050×24, no window manager. Sequential launches, default refresh settings, pointer idle. Shared host load and CPU frequency were uncontrolled.
- One excluded warm-up per app, then six pairs with alternating order. Pair 1 starts with Ubuntu. No cache flush. A preliminary display reset interrupted setup, so the complete series used Xvfb with `-noreset`.
- Startup starts immediately before spawning the process and stops when xdotool finds a visible window named Resources with that PID. Includes process launch, loader, display and polling overhead (10 ms sleep plus query cost). Default initial window sizes. This measures visibility, not first data refresh or interactive readiness.
- Resize both to 1100×800, verify geometry after three seconds, then take nine observations one second apart. Median memory per launch from /proc/PID/smaps_rollup. PSS divides shared pages proportionally. Summed RSS may count them more than once. Use the host's reported values as observed. The R11 warm-up had a substantially higher RSS than some subsequent launches.
- Count the app and descendants, including Ubuntu's resources-processes helper. Exclude Xvfb and the observer. CPU = 100 × change in process-tree ticks / (ticks per second × measured elapsed seconds), including reaped child times. Endpoints can miss very short activity. One logical CPU equals 100%. No CPU averaging across the whole machine.
- [All samples](run/samples.csv) include pair 0. [Launches and statistics](run/summary.csv) exclude it. Six pairs are exploratory. Differences are descriptive and can vary with process count, renderer, host load and refresh scheduling.

### Executables and libraries

| Logical bytes on disk | Ubuntu | R11 |
|---|---:|---:|
| Main desktop ELF | 4,820,480 | 67,144 |
| App-specific helpers shipped | 3,304,120 | 0 |
| All desktop executables | 8,124,600 | 67,144 |
| Main ELF loader and resolved libraries | 87,299,872 (130 files) | 32,391,736 (63 files) |

Ubuntu ships processes, adjust and kill helpers. Only the process collector ran alongside the main app in this series. R11's optional report CLI and authoring SDK are excluded. The Ubuntu .deb was 1,937,762 bytes with Installed-Size 8,296 KiB. There is no equivalent R11 .deb here. Shared files are counted once per main executable using the loader's --list output, excluding the lab preload, helper-only dependencies and late-loaded plugins. These files may already be installed. Their sizes do not measure extra installation space or RAM. [Per-file sizes and SHA-256](run/sizes.csv)

### Recheck or rerun

From `benchmarks/r11-resources`, use Python 3 with assertions enabled. For a new native Ubuntu 26.04 run use a dedicated X11 display with no running Resources instance, the Ubuntu resources package, GTK 3, SQLite, Xvfb, xauth and xdotool installed. The optional --capture flag requires ImageMagick and stores screenshots that may reveal process names. Use a fresh output directory.

```sh
python3 summarize.py run | diff -u run/summary.csv -
export GSETTINGS_BACKEND=memory GDK_BACKEND=x11 GTK_A11Y=none NO_AT_BRIDGE=1 GSK_RENDERER=cairo LC_ALL=C.UTF-8
xvfb-run -a -s '-noreset -screen 0 1400x1050x24' python3 bench.py \
  --ubuntu /usr/bin/resources --r11 ../../r11/resources --out native
python3 summarize.py native > native/summary.csv
python3 size.py native /usr/bin/resources ../../r11/resources /lib64/ld-linux-x86-64.so.2
```

The archived run used the unmodified [Ubuntu Resolute updates amd64 package](https://packages.ubuntu.com/resolute-updates/resources) and [R11 at 5fe5361](https://github.com/Anuppaul/Project-Zero/tree/5fe536129513a159169b1e71e48cdd96525ca347/r11). The lab extracted [these packages](packages.csv) into a private prefix, compiled GSettings schemas and used Ubuntu glibc 2.43, GTK 4.22.2 with libadwaita 1.9 for Ubuntu, and GTK 3.24.52 for R11. Both used Debian GdkPixbuf 2.42.12, host fallback libraries and the same libfakechroot preload for absolute resource and helper paths. X11 used loopback TCP. The main process can appear as ld-linux in process lists. Both commands used this additional bench.py suffix with L pointing to the extracted usr/lib/x86_64-linux-gnu directory, pixbuf containing the host GdkPixbuf symlink and FC pointing to libfakechroot.so.

```sh
--capture --prefix "$L/ld-linux-x86-64.so.2" --library-path "$PWD/pixbuf:$L" --preload "$FC"
```

The native rerun removes this lab setup and will produce a different environment. Record the OS, package version and library hashes with any new series.
