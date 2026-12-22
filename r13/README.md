# R13 · Native startup optimization

[Paired results](../research/R13.md) · [R12 baseline](../r12/) · [Controls and supported readings](../r11/README.md)

## Run

Linux x86-64, glibc 2.34+, GTK 3 and SQLite 3. The ELF embeds both layouts and the code to connect them. It shares the R11/R12 local snapshot database and latest.csv export destination. Export overwrites the previous file.

```sh
cd r13
sha256sum -c SHA256SUMS
./resources
```

![Apps at startup](run/r13.png)

## What moved off the startup path?

The [initial GTK layout](ui.xml) contains the window, Apps view, sidebar, search, menus, process models, text buffers and eight named page containers. The first full sample runs before the window is shown. Both lists retain their data while the Processes view is absent. The update interval is still one second.

[Native event handlers](resources.z) invoke the [one-time loader](lazy.z) on the first switch away from Apps or on F10. A second GtkBuilder constructs all eight [secondary page bodies](pages.z) together. That first interaction pays the deferred cost. The same pages are reused until exit.

| Native section | Responsibility |
|---|---|
| .La, .Lu | Guard construction with state page S at offset 32. Expose existing process data and text buffers to the second builder. |
| .Lv | Transfer current text from temporary labels before switching the GTK object pointers. This preserves frozen readings when paused. |
| .Lw, .Lo | Bind process renderers, plots, switches and controls. Reuse the original numeric formatting. |
| .Lt | Mount all eight pages, show their children and release the additional builder reference. |
| .XT, .Kg | Load on tab selection or F10. The window key handler handles F10 even before the export button exists. |

The application is literal x86-64 instructions, relocation references, GTK data and shared libraries. The existing native R11 resolver places the bytes. Shell concatenates fragments. Python runs external checks and observations only. No C, Rust, language compiler or assembler builds the ELF.

## Reproduce

Run the following in this directory from a complete checkout. Use a test account for screen captures. They may contain local process names. The two GUI scripts write to evidence/.

```sh
bash build.sh | cmp - resources
python3 check_layout.py
python3 summarize.py run | diff -u run/summary.csv -
bash compare.sh
xvfb-run -a -s '-screen 0 1400x1050x24' bash verify.sh
xvfb-run -a -s '-screen 0 1400x1050x24' bash desktop.sh
GSETTINGS_BACKEND=memory GDK_BACKEND=x11 LC_ALL=C.UTF-8 xvfb-run -a -s '-noreset -screen 0 1400x1050x24' bash probe.sh > local-phases.csv
```

Tests need Bash, Python 3, Xvfb, xauth, xdotool and ImageMagick. Use a clean HOME and XDG data directory when running the probes. The compare script isolates its own data and writes to a fresh output directory. The observer uses the default English window title and the click tests assume 1× display scaling.

[Check results](tests.txt) · [Extra checks](validation.txt) · [Raw measurements](run/samples.csv) · [Separate timing probes](run/phases.csv)
