# R14 · Native event-driven runtime

[Benchmark and interpretation](../research/R14.md) · [Live measurements](run/summary.csv) · [Event trace](run/events.csv) · [Controls](../r11/README.md)

## Run

From a complete checkout on Linux x86-64 with glibc 2.34+, GTK 3 and SQLite 3, use a regular desktop account. R14 shares the local database and export destination with R11–R13. Export overwrites latest.csv.

```sh
cd r14
sha256sum -c SHA256SUMS
./resources
```

![Apps view](run/r14.png)

## Runtime behavior

| Event | Work |
|---|---|
| Launch | Build the R13 shell, connect the search and icon theme signals, sample immediately and arm one 1,000 ms timer. |
| Live timer | Set the sample bit. A pending GLib callback combines work and clears the pending state before dispatch. CPU, RAM, rates, sensors and history remain live. |
| Apps or Processes visible | Read the process list once per live tick. Update the two backing stores using the R12 incremental row logic. |
| Search entry changes | Queue a filter pass. Match names case-insensitively in the existing stores. Sorting operates on the filtered view. Typing does not scan procfs. |
| F6 pause | Remove the timer and cancel pending sampling. Search continues over the frozen rows. |
| F6 resume | Restore one timer and sample immediately. |
| Hardware tab | Request only the active plot's redraw. Skip graph requests for the list and snapshot pages. Preserve the CPU detail buffer when its text is unchanged. |
| Icon theme changes | Clear the icon lookup cache. The next process scan resolves icons against the new theme. The cache clears at 1,024 entries. |
| First secondary tab or F10 | Construct the R13 secondary controls once, with the sorted process model attached. |

Linux counters still require periodic sampling. There is no busy polling loop or separate daemon. The application uses literal x86-64 instructions, GTK data and the existing native byte resolver. No C, Rust or assembler is involved. Python and shell are external observers, test drivers and fragment plumbing.

### Byte layout

- [events.z](events.z) implements GLib source lifetime, work dispatch, GTK row filtering and icon invalidation. Within state page S, offsets 36, 40, 44 and 48 hold the timer ID, pending bits, dispatch ID and logical-core toggle. Offset 56 stores the process UID. Offsets 64 and 72 hold the cached CPU text and icon index. Offsets 80 and 84 track the selected page and the first search attachment.
- [read.z](read.z) reads small process status and stat entries using Linux open, read and close. It reserves a byte for the terminator and reopens via the original full reader on overflow or a read failure. A disappeared process yields empty input. [process.z](process.z) and [cpu.z](cpu.z) retain the original parsers.
- [resources.z](resources.z) handles UI signals, sampling and page selection. For the current UID it uses GLib's user name. Other owners use the R12 lookup. [ui.xml](ui.xml) keeps the normal list stores on the initial path. The first search change creates GTK filters with sortable wrappers. Current sort settings are transferred on attachment. [lazy.z](lazy.z) shares the filtered view with the secondary builder.

## Reproduction

The application itself needs no scripts at runtime. The tests use Bash, Python 3, xdotool, Xvfb, xauth and ImageMagick. Use a clean test account and private X11 display. GUI captures may include process names and replace files in evidence/.

```sh
bash build.sh | cmp - resources
bash read-test.sh
python3 check_layout.py
python3 summarize.py run | diff -u run/summary.csv -
bash compare.sh
xvfb-run -a -s '-screen 0 1400x1050x24' bash verify.sh
xvfb-run -a -s '-screen 0 1400x1050x24' bash desktop.sh
xvfb-run -a -s '-noreset -screen 0 1400x1050x24' bash trace.sh > local-events.csv
```

The [trace harness](trace.sh) inserts [native probes](probe.z) in a temporary ELF. It records completed ticks, filter dispatches, pause and resume events separately from the production benchmark. [Observer](trace_events.py) checks that row counts remain frozen while paused and that the live cadence recovers after resume.
