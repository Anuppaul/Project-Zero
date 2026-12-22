# R11 · Resources for Linux

A desktop resource monitor and a terminal report built from the [same native components](lib/README.md). The SDK resolves literal x86-64 bytes and labels locally. Both outputs run independently of the SDK.

[Ubuntu package comparison](../benchmarks/r11-resources/) · [Research and measurements](../research/R11.md) · [Test results](results.txt) · [Desktop run](desktop.txt) · [All screenshots](evidence/) · [Authoring format](contract.txt)

![Resources Apps page](evidence/groups.png)

This revision follows the [Resources layout](https://apps.gnome.org/Resources/) with a split header, a live sidebar and a separate page for each metric. It uses the Project Zero GTK 3 runtime. Desktop decoration, fonts and icons depend on the local theme.

## Run on Ubuntu x86-64

Use a regular desktop account on Linux x86-64 with glibc 2.34+, GTK 3 and SQLite 3 shared libraries. Check the trusted checkout before launching. No project service, compiler, Python runtime or administrator privileges are needed to run either executable.

```sh
cd ~/Documents/code/Project-Zero/r11
sha256sum -c SHA256SUMS
./report
./resources
```

The lab used Debian 13 and Xvfb. Ubuntu 26.04 desktop validation is still open. If a shared library is missing, inspect the loader output for the reviewed executable with `ldd ./resources`. The CLI uses the same dynamic core including GTK 3 and SQLite, even without a display.

| View | Controls and readings |
|---|---|
| [Apps](evidence/groups.png) | Grouped process names, memory and CPU. App icons use the available theme. GPU attribution is unavailable and marked with a dash |
| [Processes](evidence/processes.png) | Sort by name, PID, user, memory, processor, threads or state. The header search button or Ctrl+F opens [search](evidence/search.png) on both tables |
| [Processor](evidence/overview.png) | CPU model, load history and uptime. The Logical CPUs switch opens [per-core readings](evidence/cores.png) |
| [Memory](evidence/memory.png) | RAM utilization history, used memory and swap |
| [GPU](evidence/hardware.png) | Optional NVIDIA device 0 via NVML or first DRM busy sensor and available thermal readings |
| [Drive](evidence/storage.png) | Aggregate throughput, filesystem capacity and device totals. The sidebar bar shows root usage |
| [Network](evidence/network.png) | Receive and send rates, combined rate history and per-interface totals, including loopback |
| [Battery](evidence/battery.png) | First supported Linux battery capacity if available |
| [Snapshots](evidence/snapshots.png) | Save readings through the header menu. Export up to 100 samples to CSV |

Compared with Ubuntu Resources, the monitor groups tasks by process name and combines devices by category. End actions are disabled. GPU load is device-level only. The app refreshes rows each second, so pause before inspecting a selection. Charts use up to sixty samples. The Drive and Network plots normalize combined activity to the peak in that window. Use the figures for absolute rates.

| Key | Action |
|---|---|
| F6 | Pause or resume periodic updates |
| F7 | Toggle GTK dark preference for this session |
| F8 | Open the About dialog |
| F9 | Save the current sample and open Snapshots |
| F10 | Export the latest 100 samples from Snapshots |

The monitor does not send signals to processes. Saving and exporting are explicit. At launch the app creates `$XDG_DATA_HOME/project-zero/resources.db` (normally `~/.local/share/project-zero/resources.db`). Each save adds one row. Export replaces `latest.csv` in that same directory. The CSV includes local time, CPU, memory and root usage percentages, and receive/send KiB/s. Process names are not stored in the database. The UI shows the last 100 saves. Older rows remain in SQLite.

## Reproduce the binaries

From r11, use a Bash shell. Concatenation orders the input fragments. The native SDK handles relocation, table construction and ELF output. Use an empty scratch directory for fresh outputs.

```bash
set -eo pipefail
export LC_ALL=C
out=$(mktemp -d)
cat lib/*.api app/resources.api app/objects.z lib/*.z app/resources.z app/style.z app/ui.xml |
  ./zero > "$out/resources"
cat lib/{base,system,cpu}.api app/report.api lib/{base,system,cpu,io}.z app/report.z |
  ./zero > "$out/report"
cmp "$out/resources" resources
cmp "$out/report" report
```

Review any new input as native code before running it. Format checks cannot establish safety. [zero.hex](zero.hex) is the literal SDK image. GtkBuilder XML, CSS and SQLite query strings are data embedded in the GUI. The system libraries implement rendering and database operations.

## Independent verification

Run in a disposable checkout. Desktop capture replaces files under evidence and the benchmark overwrites timings.csv. Both use temporary data directories. Never run desktop automation against a personal live display.

```bash
bash verify.sh
xvfb-run -a -s '-screen 0 1200x850x24' bash desktop.sh
xvfb-run -a -s '-screen 0 1200x850x24' python3 measure.py
```

Tests need Bash, GNU coreutils, awk, grep, Xvfb, xauth, xdotool and ImageMagick import. The external observer uses Python 3 and the standard library. A US keyboard and default GTK sizing are assumed for the desktop test. The lab launched Xvfb directly with a TCP display. Timing includes display and observer overhead.

<details>
<summary>Dark theme and process table</summary>

![Dark theme](evidence/dark.png)
![Processes sorted by resident memory](evidence/processes.png)

</details>
